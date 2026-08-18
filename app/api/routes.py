"""app/api/routes.py — JSON REST API for the IPO Tracker platform."""

from flask import jsonify, request
from flask_login import login_required, current_user

from app.api import api_bp
from app.extensions import db
from app.models import IPO, Bookmark, Subscription
from app.utils import admin_required


def serialize_ipo(ipo_obj, detailed=False):
    data = {
        "id": ipo_obj.id,
        "company_name": ipo_obj.company_name,
        "slug": ipo_obj.slug,
        "logo_url": ipo_obj.logo_url,
        "sector": ipo_obj.sector,
        "exchange": ipo_obj.exchange,
        "ipo_type": ipo_obj.ipo_type,
        "issue_open_date": ipo_obj.issue_open_date.isoformat() if ipo_obj.issue_open_date else None,
        "issue_close_date": ipo_obj.issue_close_date.isoformat() if ipo_obj.issue_close_date else None,
        "listing_date": ipo_obj.listing_date.isoformat() if ipo_obj.listing_date else None,
        "price_band_low": float(ipo_obj.price_band_low) if ipo_obj.price_band_low is not None else None,
        "price_band_high": float(ipo_obj.price_band_high) if ipo_obj.price_band_high is not None else None,
        "issue_price": float(ipo_obj.issue_price) if ipo_obj.issue_price is not None else None,
        "lot_size": ipo_obj.lot_size,
        "gmp": float(ipo_obj.gmp) if ipo_obj.gmp is not None else None,
        "listing_gain_pct": float(ipo_obj.listing_gain_pct) if ipo_obj.listing_gain_pct is not None else None,
        "status": ipo_obj.computed_status,
    }
    if detailed:
        data.update({
            "face_value": float(ipo_obj.face_value) if ipo_obj.face_value is not None else None,
            "min_investment": float(ipo_obj.min_investment) if ipo_obj.min_investment is not None else None,
            "max_investment": float(ipo_obj.max_investment) if ipo_obj.max_investment is not None else None,
            "issue_size_cr": float(ipo_obj.issue_size_cr) if ipo_obj.issue_size_cr is not None else None,
            "fresh_issue_cr": float(ipo_obj.fresh_issue_cr) if ipo_obj.fresh_issue_cr is not None else None,
            "offer_for_sale_cr": float(ipo_obj.offer_for_sale_cr) if ipo_obj.offer_for_sale_cr is not None else None,
            "retail_quota_pct": float(ipo_obj.retail_quota_pct) if ipo_obj.retail_quota_pct is not None else None,
            "qib_quota_pct": float(ipo_obj.qib_quota_pct) if ipo_obj.qib_quota_pct is not None else None,
            "nii_quota_pct": float(ipo_obj.nii_quota_pct) if ipo_obj.nii_quota_pct is not None else None,
            "registrar": ipo_obj.registrar,
            "lead_manager": ipo_obj.lead_manager,
            "description": ipo_obj.description,
            "pros": ipo_obj.pros_list,
            "cons": ipo_obj.cons_list,
            "objects_of_issue": ipo_obj.objects_list,
            "prospectus_url": ipo_obj.prospectus_url,
            "subscriptions": [
                {
                    "day_number": s.day_number,
                    "retail_times": float(s.retail_times or 0),
                    "qib_times": float(s.qib_times or 0),
                    "nii_times": float(s.nii_times or 0),
                    "overall_times": float(s.overall_times or 0),
                }
                for s in ipo_obj.subscriptions.order_by(Subscription.day_number).all()
            ],
            "financials": [
                {
                    "fiscal_year": f.fiscal_year,
                    "revenue_cr": float(f.revenue_cr) if f.revenue_cr is not None else None,
                    "profit_cr": float(f.profit_cr) if f.profit_cr is not None else None,
                    "assets_cr": float(f.assets_cr) if f.assets_cr is not None else None,
                    "net_worth_cr": float(f.net_worth_cr) if f.net_worth_cr is not None else None,
                    "borrowings_cr": float(f.borrowings_cr) if f.borrowings_cr is not None else None,
                    "cash_flow_cr": float(f.cash_flow_cr) if f.cash_flow_cr is not None else None,
                    "eps": float(f.eps) if f.eps is not None else None,
                    "pe_ratio": float(f.pe_ratio) if f.pe_ratio is not None else None,
                    "roe_pct": float(f.roe_pct) if f.roe_pct is not None else None,
                    "roce_pct": float(f.roce_pct) if f.roce_pct is not None else None,
                    "dividend_pct": float(f.dividend_pct) if f.dividend_pct is not None else None,
                }
                for f in ipo_obj.financials.all()
            ],
        })
    return data


@api_bp.route("/ipos", methods=["GET"])
@login_required
def get_ipos():
    """GET /api/ipos — list all IPOs with optional filters & pagination."""
    query = IPO.query

    status = request.args.get("status")
    if status:
        query = query.filter(IPO.status == status)

    sector = request.args.get("sector")
    if sector:
        query = query.filter(IPO.sector == sector)

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    pagination = query.order_by(IPO.updated_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "success": True,
        "page": pagination.page,
        "pages": pagination.pages,
        "total": pagination.total,
        "data": [serialize_ipo(i) for i in pagination.items],
    })


@api_bp.route("/ipo/<int:ipo_id>", methods=["GET"])
@login_required
def get_ipo(ipo_id):
    """GET /api/ipo/<id> — single IPO with full detail."""
    ipo_obj = db.session.get(IPO, ipo_id)
    if not ipo_obj:
        return jsonify({"success": False, "error": "IPO not found"}), 404
    return jsonify({"success": True, "data": serialize_ipo(ipo_obj, detailed=True)})


@api_bp.route("/ipo", methods=["POST"])
@login_required
@admin_required
def create_ipo():
    """POST /api/ipo — create a new IPO (admin only)."""
    payload = request.get_json(silent=True) or {}
    if not payload.get("company_name"):
        return jsonify({"success": False, "error": "company_name is required"}), 400

    ipo_obj = IPO(**{k: v for k, v in payload.items() if hasattr(IPO, k)})
    ipo_obj.slug = ipo_obj.generate_slug()
    db.session.add(ipo_obj)
    db.session.commit()

    return jsonify({"success": True, "data": serialize_ipo(ipo_obj)}), 201


@api_bp.route("/ipo/<int:ipo_id>", methods=["PUT"])
@login_required
@admin_required
def update_ipo(ipo_id):
    """PUT /api/ipo/<id> — update an existing IPO (admin only)."""
    ipo_obj = db.session.get(IPO, ipo_id)
    if not ipo_obj:
        return jsonify({"success": False, "error": "IPO not found"}), 404

    payload = request.get_json(silent=True) or {}
    for key, value in payload.items():
        if hasattr(ipo_obj, key) and key not in ("id", "slug"):
            setattr(ipo_obj, key, value)
    db.session.commit()

    return jsonify({"success": True, "data": serialize_ipo(ipo_obj)})


@api_bp.route("/ipo/<int:ipo_id>", methods=["DELETE"])
@login_required
@admin_required
def delete_ipo(ipo_id):
    """DELETE /api/ipo/<id> — remove an IPO (admin only)."""
    ipo_obj = db.session.get(IPO, ipo_id)
    if not ipo_obj:
        return jsonify({"success": False, "error": "IPO not found"}), 404

    db.session.delete(ipo_obj)
    db.session.commit()
    return jsonify({"success": True, "message": "IPO deleted"})


@api_bp.route("/search", methods=["GET"])
@login_required
def search():
    """GET /api/search?q=&sector=&exchange=&status= — full text-ish search."""
    q = request.args.get("q", "").strip()
    query = IPO.query
    if q:
        query = query.filter(IPO.company_name.ilike(f"%{q}%"))
    for field, column in (("sector", IPO.sector), ("exchange", IPO.exchange), ("status", IPO.status)):
        val = request.args.get(field)
        if val:
            query = query.filter(column == val)

    results = query.order_by(IPO.company_name.asc()).limit(50).all()
    return jsonify({"success": True, "count": len(results), "data": [serialize_ipo(i) for i in results]})


@api_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard_data():
    """GET /api/dashboard — current user's bookmarks & quick stats as JSON."""
    bookmarked_ids = [b.ipo_id for b in Bookmark.query.filter_by(user_id=current_user.id).all()]
    ipos = IPO.query.filter(IPO.id.in_(bookmarked_ids)).all() if bookmarked_ids else []

    return jsonify({
        "success": True,
        "data": {
            "bookmarked_count": len(ipos),
            "bookmarked_ipos": [serialize_ipo(i) for i in ipos],
        },
    })
