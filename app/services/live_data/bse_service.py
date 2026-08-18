"""
app/services/live_data/bse_service.py

Stub for pulling live IPO data from the Bombay Stock Exchange (BSE).
Mirrors nse_service.py's structure and contract — see that file for the
detailed wiring notes; the same considerations (no stable free public API,
prefer a licensed vendor) apply here.

Expected normalized dict shape (one per IPO):
  {
    "source": "bse",
    "external_id": str,
    "company_name": str,
    "exchange": "BSE",
    "issue_open_date": "YYYY-MM-DD" | None,
    "issue_close_date": "YYYY-MM-DD" | None,
    "price_band_low": float | None,
    "price_band_high": float | None,
    "status": "upcoming" | "open" | "closed" | "listed",
  }
"""

import os
from flask import current_app


def is_configured():
    return bool(os.environ.get("BSE_API_KEY"))


def _fetch_raw():
    """See nse_service._fetch_raw() for the pattern to follow once a real
    BSE data source is selected."""
    raise NotImplementedError(
        "BSE live data source not configured. Set BSE_API_KEY in .env once a "
        "data provider is selected, then implement _fetch_raw() in "
        "app/services/live_data/bse_service.py."
    )


def fetch():
    if not is_configured():
        current_app.logger.info("BSE live data skipped — BSE_API_KEY not set.")
        return []

    try:
        raw = _fetch_raw()
    except NotImplementedError as e:
        current_app.logger.warning(str(e))
        return []

    # TODO: normalize `raw` into the documented shape above.
    return []
