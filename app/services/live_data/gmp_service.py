"""
app/services/live_data/gmp_service.py

Stub for pulling Grey Market Premium (GMP) figures from a third-party
tracker. GMP is inherently unofficial/unregulated — there is no exchange
API for it, so this will always be a scrape or a paid data vendor.

Expected normalized dict shape (one per IPO):
  {
    "source": "gmp",
    "company_name": str,       # matched against IPO.company_name (fuzzy match recommended)
    "gmp": float,               # ₹ premium
    "expected_listing_price": float | None,
    "as_of": "YYYY-MM-DDTHH:MM:SS",
  }

NOTE ON MATCHING: GMP sources rarely expose a stable external ID, so
sync_service.py matches these records to IPO rows by normalized company
name. Keep that matching logic centralized in sync_service, not here.
"""

import os
from flask import current_app


def is_configured():
    return bool(os.environ.get("GMP_API_KEY") or os.environ.get("GMP_SOURCE_URL"))


def _fetch_raw():
    raise NotImplementedError(
        "GMP live data source not configured. Set GMP_API_KEY or GMP_SOURCE_URL "
        "in .env once a data provider is selected, then implement _fetch_raw() "
        "in app/services/live_data/gmp_service.py."
    )


def fetch():
    if not is_configured():
        current_app.logger.info("GMP live data skipped — no GMP source configured.")
        return []

    try:
        raw = _fetch_raw()
    except NotImplementedError as e:
        current_app.logger.warning(str(e))
        return []

    # TODO: normalize `raw` into the documented shape above.
    return []
