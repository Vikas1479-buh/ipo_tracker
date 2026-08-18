"""
app/services/live_data/subscription_service.py

Stub for pulling live subscription (bid-to-issue-size ratio) data during an
IPO's bidding window. Exchanges publish this intraday for open issues.

Expected normalized dict shape (one per IPO per snapshot):
  {
    "source": "subscription",
    "company_name": str,
    "day_number": int,
    "retail_times": float,
    "qib_times": float,
    "nii_times": float,
    "overall_times": float,
    "as_of": "YYYY-MM-DDTHH:MM:SS",
  }

Once wired up, sync_service.py maps these onto app.models.Subscription rows
(matched by IPO + day_number, inserting a new snapshot rather than
overwriting history — subscription data is meant to show a trend over the
bidding window).
"""

import os
from flask import current_app


def is_configured():
    return bool(os.environ.get("SUBSCRIPTION_API_KEY"))


def _fetch_raw():
    raise NotImplementedError(
        "Subscription live data source not configured. Set SUBSCRIPTION_API_KEY "
        "in .env once a data provider is selected, then implement _fetch_raw() "
        "in app/services/live_data/subscription_service.py."
    )


def fetch():
    if not is_configured():
        current_app.logger.info("Subscription live data skipped — SUBSCRIPTION_API_KEY not set.")
        return []

    try:
        raw = _fetch_raw()
    except NotImplementedError as e:
        current_app.logger.warning(str(e))
        return []

    # TODO: normalize `raw` into the documented shape above.
    return []
