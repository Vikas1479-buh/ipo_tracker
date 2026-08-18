"""
app/services/live_data/sync_service.py

Orchestrates all live-data providers (NSE, BSE, GMP, subscription, listing,
news) and merges their results into the database. Every provider's fetch()
degrades gracefully to [] when unconfigured, so run_full_sync() is always
safe to call — it simply does nothing for providers that haven't been wired
up yet.

Trigger this via:
  - `flask sync-live-data` (CLI command, registered in app/__init__.py)
  - a scheduler (see app/services/live_data/scheduler.py) for automatic
    periodic syncing once real providers are configured
  - a hosting platform's scheduled-job feature / OS cron, same pattern as
    `flask check-notifications` (see app/services/notification_service.py)
"""

from datetime import datetime

from flask import current_app

from app.extensions import db
from app.models import IPO, Subscription
from app.services.live_data import nse_service, bse_service, gmp_service, subscription_service, listing_service, news_service


def _match_ipo_by_name(company_name):
    """Best-effort match of an external record to an existing IPO row by
    name. Real integrations should consider fuzzy matching (e.g. rapidfuzz)
    since external sources rarely use identical company name formatting."""
    if not company_name:
        return None
    return IPO.query.filter(IPO.company_name.ilike(company_name.strip())).first()


def sync_gmp():
    updated = 0
    for record in gmp_service.fetch():
        ipo = _match_ipo_by_name(record.get("company_name"))
        if not ipo:
            continue
        ipo.gmp = record.get("gmp", ipo.gmp)
        if record.get("expected_listing_price") is not None:
            ipo.expected_listing_price = record["expected_listing_price"]
        updated += 1
    if updated:
        db.session.commit()
    return updated


def sync_subscriptions():
    created = 0
    for record in subscription_service.fetch():
        ipo = _match_ipo_by_name(record.get("company_name"))
        if not ipo:
            continue
        exists = Subscription.query.filter_by(ipo_id=ipo.id, day_number=record.get("day_number")).first()
        if exists:
            exists.retail_times = record.get("retail_times", exists.retail_times)
            exists.qib_times = record.get("qib_times", exists.qib_times)
            exists.nii_times = record.get("nii_times", exists.nii_times)
            exists.overall_times = record.get("overall_times", exists.overall_times)
        else:
            db.session.add(Subscription(
                ipo_id=ipo.id, day_number=record.get("day_number", 1),
                retail_times=record.get("retail_times", 0), qib_times=record.get("qib_times", 0),
                nii_times=record.get("nii_times", 0), overall_times=record.get("overall_times", 0),
            ))
        created += 1
    if created:
        db.session.commit()
    return created


def sync_listing_status():
    updated = 0
    for record in listing_service.fetch():
        ipo = _match_ipo_by_name(record.get("company_name"))
        if not ipo:
            continue
        ipo.current_market_price = record.get("current_market_price", ipo.current_market_price)
        ipo.listing_gain_pct = record.get("listing_gain_pct", ipo.listing_gain_pct)
        updated += 1
    if updated:
        db.session.commit()
    return updated


def sync_exchange_data():
    """NSE + BSE: new/updated issue metadata (dates, price bands, status)."""
    updated = 0
    for record in nse_service.fetch() + bse_service.fetch():
        ipo = _match_ipo_by_name(record.get("company_name"))
        if not ipo:
            continue  # New-issue creation intentionally left to admins/News sync, not silent auto-creation
        for field in ("issue_open_date", "issue_close_date", "price_band_low", "price_band_high", "status"):
            if record.get(field) is not None:
                setattr(ipo, field, record[field])
        updated += 1
    if updated:
        db.session.commit()
    return updated


def run_full_sync():
    """Runs every provider sync and returns a summary dict for logging."""
    summary = {
        "exchange": sync_exchange_data(),
        "gmp": sync_gmp(),
        "subscriptions": sync_subscriptions(),
        "listing_status": sync_listing_status(),
    }
    current_app.logger.info(f"Live data sync complete: {summary}")
    return summary
