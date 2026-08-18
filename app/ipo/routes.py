"""app/ipo/routes.py — IPO listing, detail, search, filters, comparison, CSV export.
Login required for all data-viewing routes (per product decision: browse/search/
detail/compare/calendar/analytics are gated; only the marketing pages under
app/main/ stay public)."""

import csv
import io

from flask import render_template, request, flash, redirect, url_for, current_app, Response
from flask_login import current_user, login_required
from sqlalchemy.orm import joinedload

from app.ipo import ipo_bp
from app.extensions import db, limiter
from app.models import IPO, Bookmark, Review
from app.forms import SearchForm, ReviewForm
from app.utils import log_activity
from app.services import analytics_service


@ipo_bp.route("/")
@login_required
def list_ipos():
    """Main IPO listing page with multi-select filters, price range, year, sorting, pagination."""
    form = SearchForm(request.args, meta={"csrf": False})

    sectors = [s[0] for s in db.session.query(IPO.sector).distinct().all() if s[0]]
    form.sector.choices = [("", "All Sectors")] + [(s, s) for s in sectors]

    years = sorted(
        {d.year for (d,) in db.session.query(IPO.issue_open_date).filter(IPO.issue_open_date.isnot(None)).all()},
        reverse=True,
    )

    query = IPO.query

    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(IPO.company_name.ilike(f"%{q}%"))

    # Multi-select filters (checkboxes submit repeated keys, e.g. ?sector=IT&sector=Healthcare)
    selected_sectors = request.args.getlist("sector")
    if selected_sectors:
        query = query.filter(IPO.sector.in_(selected_sectors))

    selected_exchanges = request.args.getlist("exchange")
    if selected_exchanges:
        query = query.filter(db.or_(*[IPO.exchange.ilike(f"%{e}%") for e in selected_exchanges]))

    selected_statuses = request.args.getlist("status")
    if selected_statuses:
        query = query.filter(IPO.status.in_(selected_statuses))

    ipo_type = request.args.get("type", "").strip()
    if ipo_type:
        query = query.filter(IPO.ipo_type == ipo_type)

    year = request.args.get("year", type=int)
    if year:
        query = query.filter(db.extract("year", IPO.issue_open_date) == year)

    price_min = request.args.get("price_min", type=float)
    if price_min is not None:
        query = query.filter(IPO.issue_price >= price_min)

    price_max = request.args.get("price_max", type=float)
    if price_max is not None:
        query = query.filter(IPO.issue_price <= price_max)

    sort = request.args.get("sort", "recent")
    sort_map = {
        "recent": IPO.updated_at.desc(),
        "name_asc": IPO.company_name.asc(),
        "name_desc": IPO.company_name.desc(),
        "gain_desc": IPO.listing_gain_pct.desc(),
        "open_date": IPO.issue_open_date.desc(),
    }
    query = query.order_by(sort_map.get(sort, IPO.updated_at.desc()))

    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["IPOS_PER_PAGE"]
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return render_template(
        "ipo/list.html", form=form, ipos=pagination.items, pagination=pagination, sort=sort,
        years=years, selected_sectors=selected_sectors, selected_exchanges=selected_exchanges,
        selected_statuses=selected_statuses, price_min=price_min, price_max=price_max, year=year,
    )


@ipo_bp.route("/autocomplete")
@login_required
def autocomplete():
    """GET /ipo/autocomplete?q=... — lightweight JSON endpoint for the instant-search dropdown."""
    from flask import jsonify

    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify({"results": []})

    matches = (
        IPO.query.filter(IPO.company_name.ilike(f"%{q}%"))
        .order_by(IPO.company_name.asc())
        .limit(8)
        .all()
    )
    return jsonify({
        "results": [
            {
                "name": ipo.company_name,
                "slug": ipo.slug,
                "sector": ipo.sector,
                "status": ipo.computed_status,
                "url": url_for("ipo.detail", slug=ipo.slug),
            }
            for ipo in matches
        ]
    })


@ipo_bp.route("/<string:slug>")
@login_required
def detail(slug):
    ipo_obj = IPO.query.filter_by(slug=slug).first_or_404()

    if current_user.is_authenticated:
        log_activity(current_user.id, ipo_obj.id, "viewed")
        is_bookmarked = Bookmark.query.filter_by(user_id=current_user.id, ipo_id=ipo_obj.id).first() is not None
    else:
        is_bookmarked = False

    subscriptions = ipo_obj.subscriptions.order_by("day_number").all()
    financials = ipo_obj.financials.all()  # already ordered fiscal_year desc
    reviews = (
        ipo_obj.reviews.options(joinedload(Review.user))  # avoid N+1 on r.user.full_name in the template
        .order_by(Review.created_at.desc())
        .limit(10)
        .all()
    )
    review_form = ReviewForm()

    similar = IPO.query.filter(
        IPO.sector == ipo_obj.sector, IPO.id != ipo_obj.id
    ).limit(4).all()

    return render_template(
        "ipo/detail.html",
        ipo=ipo_obj,
        subscriptions=subscriptions,
        financials=financials,
        reviews=reviews,
        review_form=review_form,
        is_bookmarked=is_bookmarked,
        similar=similar,
    )


@ipo_bp.route("/<string:slug>/review", methods=["POST"])
@login_required
@limiter.limit("10 per hour")
def add_review(slug):
    ipo_obj = IPO.query.filter_by(slug=slug).first_or_404()
    form = ReviewForm()
    if form.validate_on_submit():
        existing = Review.query.filter_by(user_id=current_user.id, ipo_id=ipo_obj.id).first()
        if existing:
            existing.rating = int(form.rating.data)
            existing.comment = form.comment.data
            db.session.commit()
            flash("Your review has been updated.", "success")
        else:
            review = Review(
                user_id=current_user.id,
                ipo_id=ipo_obj.id,
                rating=int(form.rating.data),
                comment=form.comment.data,
            )
            db.session.add(review)
            db.session.commit()
            flash("Your review has been posted.", "success")
    return redirect(url_for("ipo.detail", slug=slug))


@ipo_bp.route("/<string:slug>/bookmark", methods=["POST"])
@login_required
def toggle_bookmark(slug):
    ipo_obj = IPO.query.filter_by(slug=slug).first_or_404()
    existing = Bookmark.query.filter_by(user_id=current_user.id, ipo_id=ipo_obj.id).first()

    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash("Removed from watchlist.", "info")
    else:
        db.session.add(Bookmark(user_id=current_user.id, ipo_id=ipo_obj.id))
        db.session.commit()
        log_activity(current_user.id, ipo_obj.id, "bookmarked")
        flash("Added to watchlist.", "success")

    return redirect(url_for("ipo.detail", slug=slug))


@ipo_bp.route("/compare")
@login_required
def compare():
    """Compare up to 4 IPOs side by side via ?ids=1,2,3"""
    ids_param = request.args.get("ids", "")
    ids = [int(i) for i in ids_param.split(",") if i.strip().isdigit()][:4]
    ipos = IPO.query.filter(IPO.id.in_(ids)).all() if ids else []
    all_ipos = IPO.query.order_by(IPO.company_name.asc()).all()
    return render_template("ipo/compare.html", ipos=ipos, all_ipos=all_ipos)


@ipo_bp.route("/calendar")
@login_required
def calendar():
    ipos = IPO.query.filter(IPO.issue_open_date.isnot(None)).order_by(IPO.issue_open_date.asc()).all()
    return render_template("ipo/calendar.html", ipos=ipos)


@ipo_bp.route("/analytics")
@login_required
def analytics():
    stats = analytics_service.summary_stats()
    sector_data = analytics_service.sector_distribution()
    gains_data = analytics_service.listing_gains_top()
    monthly_data = analytics_service.monthly_ipo_counts()
    return render_template(
        "ipo/analytics.html",
        stats=stats, sector_data=sector_data, gains_data=gains_data, monthly_data=monthly_data,
    )


@ipo_bp.route("/<int:ipo_id>/subscription-trend.json")
@login_required
def subscription_trend_json(ipo_id):
    from flask import jsonify
    return jsonify(analytics_service.subscription_trend(ipo_id))


@ipo_bp.route("/export.csv")
@login_required
def export_csv():
    """Export the current filtered IPO list to CSV."""
    query = IPO.query.order_by(IPO.company_name.asc())

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Company Name", "Sector", "Exchange", "Type", "Open Date", "Close Date",
        "Listing Date", "Issue Price", "Lot Size", "Issue Size (Cr)", "GMP",
        "Listing Gain %", "Status"
    ])
    for ipo_obj in query.all():
        writer.writerow([
            ipo_obj.company_name, ipo_obj.sector, ipo_obj.exchange, ipo_obj.ipo_type,
            ipo_obj.issue_open_date, ipo_obj.issue_close_date, ipo_obj.listing_date,
            ipo_obj.issue_price, ipo_obj.lot_size, ipo_obj.issue_size_cr, ipo_obj.gmp,
            ipo_obj.listing_gain_pct, ipo_obj.computed_status,
        ])

    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=ipo_data_export.csv"
    return response
