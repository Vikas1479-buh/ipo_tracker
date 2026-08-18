"""
app/services/live_data/listing_service.py

Stub for pulling post-listing performance data (listing-day price, current
market price) so app.models.IPO.current_market_price and listing_gain_pct
can be kept fresh after an IPO debuts.

Expected normalized dict shape (one per listed IPO):
  {
    "source": "listing",
    "company_name": str,
    "listing_price": float,
    "current_market_price": float,
    "listing_gain_pct": float,
    "as_of": "YYYY-MM-DDTHH:MM:SS",
  }
"""

import os
from flask import current_app


def is_configured():
    return bool(os.environ.get("LISTING_API_KEY"))


def _fetch_raw():
    raise NotImplementedError(
        "Listing status live data source not configured. Set LISTING_API_KEY "
        "in .env once a data provider is selected, then implement _fetch_raw() "
        "in app/services/live_data/listing_service.py."
    )


def fetch():
    if not is_configured():
        current_app.logger.info("Listing status live data skipped — LISTING_API_KEY not set.")
        return []

    try:
        raw = _fetch_raw()
    except NotImplementedError as e:
        current_app.logger.warning(str(e))
        return []

    # TODO: normalize `raw` into the documented shape above.
    return []
