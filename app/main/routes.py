"""app/main/routes.py — landing page and static info pages."""

from datetime import date
from flask import render_template, request, flash, redirect, url_for
from sqlalchemy import func

from app.main import main_bp
from app.extensions import db, limiter, cache
from app.models import IPO, Subscription, NewsArticle


@cache.memoize(timeout=120)
def _compute_home_stats():
    today = date.today()
    total_ipos = IPO.query.count()
    avg_gain = db.session.query(func.avg(IPO.listing_gain_pct)).scalar() or 0
    upcoming_count = IPO.query.filter(IPO.issue_open_date > today).count()
    open_count = IPO.query.filter(
        IPO.issue_open_date <= today, IPO.issue_close_date >= today
    ).count()
    listed_count = IPO.query.filter(IPO.listing_date.isnot(None), IPO.listing_date <= today).count()

    most_subscribed = (
        db.session.query(IPO, func.max(Subscription.overall_times).label("max_sub"))
        .join(Subscription, Subscription.ipo_id == IPO.id)
        .group_by(IPO.id)
        .order_by(func.max(Subscription.overall_times).desc())
        .first()
    )

    return {
        "total_ipos": total_ipos,
        "avg_gain": round(float(avg_gain), 2),
        "upcoming_count": upcoming_count,
        "open_count": open_count,
        "listed_count": listed_count,
        "most_subscribed_name": most_subscribed[0].company_name if most_subscribed else "—",
        "most_subscribed_value": round(float(most_subscribed[1]), 2) if most_subscribed else 0,
    }


@main_bp.route("/")
def home():
    today = date.today()

    upcoming = IPO.query.filter(IPO.issue_open_date > today).order_by(IPO.issue_open_date.asc()).limit(6).all()
    open_ipos = IPO.query.filter(
        IPO.issue_open_date <= today, IPO.issue_close_date >= today
    ).order_by(IPO.issue_close_date.asc()).limit(6).all()
    recently_listed = IPO.query.filter(
        IPO.listing_date <= today, IPO.listing_date.isnot(None)
    ).order_by(IPO.listing_date.desc()).limit(6).all()
    top_performing = IPO.query.filter(
        IPO.listing_gain_pct.isnot(None)
    ).order_by(IPO.listing_gain_pct.desc()).limit(6).all()
    latest_news = NewsArticle.query.order_by(NewsArticle.published_at.desc()).limit(4).all()

    stats = _compute_home_stats()

    return render_template(
        "main/home.html",
        upcoming=upcoming,
        open_ipos=open_ipos,
        recently_listed=recently_listed,
        top_performing=top_performing,
        latest_news=latest_news,
        stats=stats,
    )


@main_bp.route("/about")
def about():
    return render_template("main/about.html")


@main_bp.route("/faq")
def faq():
    return render_template("main/faq.html")


@main_bp.route("/contact", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def contact():
    if request.method == "POST":
        flash("Thanks for reaching out — our team will get back to you shortly.", "success")
        return redirect(url_for("main.contact"))
    return render_template("main/contact.html")


@main_bp.route("/news")
def news():
    query = NewsArticle.query

    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(
            db.or_(NewsArticle.title.ilike(f"%{q}%"), NewsArticle.summary.ilike(f"%{q}%"))
        )

    category = request.args.get("category", "").strip()
    if category:
        query = query.filter(NewsArticle.category == category)

    page = request.args.get("page", 1, type=int)
    pagination = query.order_by(NewsArticle.published_at.desc()).paginate(page=page, per_page=8, error_out=False)

    trending = NewsArticle.query.filter_by(is_trending=True).order_by(NewsArticle.published_at.desc()).limit(5).all()
    categories = [c[0] for c in db.session.query(NewsArticle.category).distinct().all() if c[0]]

    return render_template(
        "main/news.html",
        articles=pagination.items, pagination=pagination,
        trending=trending, categories=categories,
        active_category=category, q=q,
    )


@main_bp.route("/news/<string:slug>")
def news_detail(slug):
    article = NewsArticle.query.filter_by(slug=slug).first_or_404()
    related = (
        NewsArticle.query.filter(NewsArticle.category == article.category, NewsArticle.id != article.id)
        .order_by(NewsArticle.published_at.desc()).limit(4).all()
    )
    return render_template("main/news_detail.html", article=article, related=related)
