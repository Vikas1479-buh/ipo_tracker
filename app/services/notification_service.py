"""
app/services/notification_service.py

Detects watchlist-relevant IPO events (opening today, closing today, listing
today) and creates in-app Notification rows + sends opt-in email reminders.

This is designed to be triggered by:
  - the `flask check-notifications` CLI command (see app/__init__.py), which
    can be scheduled via OS cron, a Supabase scheduled Edge Function, or a
    GitHub Actions cron workflow (see deployment docs)
  - or called directly from a background scheduler (APScheduler) if one is
    wired up later — see the Live Data service layer for that pattern.

Kept idempotent: re-running on the same day won't create duplicate
notifications for the same user/IPO/event.
"""

from datetime import date

from flask import current_app, url_for
from flask_mail import Message

from app.extensions import db, mail
from app.models import IPO, Bookmark, Notification, User


def _already_notified_today(user_id, ipo_id, notif_type):
    today_start = date.today()
    return (
        Notification.query.filter_by(user_id=user_id, ipo_id=ipo_id, notif_type=notif_type)
        .filter(db.func.date(Notification.created_at) == today_start)
        .first()
        is not None
    )


def _watchers_for(ipo_id):
    """Users who bookmarked this IPO and have email reminders enabled."""
    return (
        User.query.join(Bookmark, Bookmark.user_id == User.id)
        .filter(Bookmark.ipo_id == ipo_id, User.is_active_account.is_(True))
        .all()
    )


def _notify(user, ipo, notif_type, title, message):
    if _already_notified_today(user.id, ipo.id, notif_type):
        return False

    notif = Notification(user_id=user.id, ipo_id=ipo.id, notif_type=notif_type, title=title, message=message)
    db.session.add(notif)
    db.session.commit()

    if user.notify_email and user.email_verified and current_app.config.get("MAIL_USERNAME"):
        try:
            detail_url = url_for("ipo.detail", slug=ipo.slug, _external=True)
            msg = Message(title, recipients=[user.email], body=f"{message}\n\nView details: {detail_url}")
            mail.send(msg)
        except Exception as e:  # pragma: no cover - best-effort email delivery
            current_app.logger.warning(f"Failed to send reminder email to {user.email}: {e}")

    return True


def check_and_notify_watchlist_events():
    """
    Scans all IPOs for today's opening/closing/listing events and notifies
    every user who has bookmarked that IPO. Returns a summary dict for logging.
    """
    today = date.today()
    summary = {"opening": 0, "closing": 0, "listing": 0}

    opening_today = IPO.query.filter(IPO.issue_open_date == today).all()
    for ipo in opening_today:
        for user in _watchers_for(ipo.id):
            if _notify(
                user, ipo, "opening",
                f"{ipo.company_name} opens for bidding today",
                f"{ipo.company_name} is now open for subscription. Price band: ₹{ipo.price_band_low}–₹{ipo.price_band_high}.",
            ):
                summary["opening"] += 1

    closing_today = IPO.query.filter(IPO.issue_close_date == today).all()
    for ipo in closing_today:
        for user in _watchers_for(ipo.id):
            if _notify(
                user, ipo, "closing",
                f"{ipo.company_name} closes for bidding today",
                f"Last day to apply for {ipo.company_name}. Bidding closes today.",
            ):
                summary["closing"] += 1

    listing_today = IPO.query.filter(IPO.listing_date == today).all()
    for ipo in listing_today:
        for user in _watchers_for(ipo.id):
            if _notify(
                user, ipo, "listing",
                f"{ipo.company_name} lists today",
                f"{ipo.company_name} debuts on the exchange today. Check its listing performance.",
            ):
                summary["listing"] += 1

    return summary
