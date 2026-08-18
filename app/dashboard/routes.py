"""app/dashboard/routes.py — logged-in user's personal dashboard with portfolio-style widgets."""

from datetime import date

from flask import render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app.dashboard import dashboard_bp
from app.extensions import db
from app.models import Bookmark, ActivityLog, IPO, Notification, Subscription


@dashboard_bp.route("/")
@login_required
def index():
    bookmarked_ipos = (
        IPO.query.join(Bookmark, Bookmark.ipo_id == IPO.id)
        .filter(Bookmark.user_id == current_user.id)
        .order_by(Bookmark.created_at.desc())
        .all()
    )

    recent_activity = (
        ActivityLog.query.options(joinedload(ActivityLog.ipo))  # avoid N+1 on log.ipo.company_name in the template
        .filter_by(user_id=current_user.id, action="viewed")
        .order_by(ActivityLog.created_at.desc())
        .limit(10)
        .all()
    )

    unread_notifications = Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).order_by(Notification.created_at.desc()).limit(10).all()

    # ---- Portfolio widget: bookmarked IPOs broken down by lifecycle stage ----
    today = date.today()
    portfolio = {"upcoming": 0, "open": 0, "closed": 0, "listed": 0}
    total_min_investment = 0
    gains = []
    for ipo in bookmarked_ipos:
        portfolio[ipo.computed_status] = portfolio.get(ipo.computed_status, 0) + 1
        if ipo.computed_status in ("upcoming", "open") and ipo.min_investment:
            total_min_investment += float(ipo.min_investment)
        if ipo.listing_gain_pct is not None:
            gains.append(float(ipo.listing_gain_pct))

    avg_gain = round(sum(gains) / len(gains), 2) if gains else None

    # ---- Sector allocation widget (donut chart data) ----
    sector_counts = {}
    for ipo in bookmarked_ipos:
        sector = ipo.sector or "Other"
        sector_counts[sector] = sector_counts.get(sector, 0) + 1
    sector_allocation = {"labels": list(sector_counts.keys()), "data": list(sector_counts.values())}

    # ---- Subscription analytics widget (avg overall subscription of watched IPOs) ----
    sub_labels, sub_values = [], []
    for ipo in bookmarked_ipos:
        latest_sub = ipo.overall_subscription
        if latest_sub is not None:
            sub_labels.append(ipo.company_name)
            sub_values.append(float(latest_sub))
    subscription_analytics = {"labels": sub_labels, "data": sub_values}

    # ---- IPO calendar widget: next key dates across the watchlist ----
    calendar_events = []
    for ipo in bookmarked_ipos:
        if ipo.issue_open_date and ipo.issue_open_date >= today:
            calendar_events.append(("Opens", ipo, ipo.issue_open_date))
        if ipo.issue_close_date and ipo.issue_close_date >= today:
            calendar_events.append(("Closes", ipo, ipo.issue_close_date))
        if ipo.listing_date and ipo.listing_date >= today:
            calendar_events.append(("Lists", ipo, ipo.listing_date))
    calendar_events.sort(key=lambda e: e[2])
    calendar_events = calendar_events[:6]

    return render_template(
        "dashboard/index.html",
        bookmarked_ipos=bookmarked_ipos,
        recent_activity=recent_activity,
        unread_notifications=unread_notifications,
        avg_gain=avg_gain,
        portfolio=portfolio,
        total_min_investment=total_min_investment,
        sector_allocation=sector_allocation,
        subscription_analytics=subscription_analytics,
        calendar_events=calendar_events,
    )


@dashboard_bp.route("/notifications/mark-read/<int:notification_id>", methods=["POST"])
@login_required
def mark_notification_read(notification_id):
    notif = Notification.query.filter_by(id=notification_id, user_id=current_user.id).first_or_404()
    notif.is_read = True
    db.session.commit()
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/notifications/mark-all-read", methods=["POST"])
@login_required
def mark_all_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    flash("All notifications marked as read.", "success")
    return redirect(url_for("dashboard.index"))
