"""
app/services/live_data/nse_service.py

Stub for pulling live IPO data from the National Stock Exchange (NSE).

WIRING THIS UP FOR REAL:
  1. NSE doesn't publish a stable public API; most integrations either
     scrape the public IPO pages (fragile, ToS-sensitive) or use a paid
     market-data vendor that resells NSE feeds (e.g. via a licensed API).
  2. Set NSE_API_BASE_URL / NSE_API_KEY in .env once you have a source.
  3. Implement _fetch_raw() below to call that source and return raw JSON.
  4. fetch() normalizes the raw response into the shared shape consumed by
     sync_service.py — keep that normalization here, not in the orchestrator.

Expected normalized dict shape (one per IPO):
  {
    "source": "nse",
    "external_id": str,          # NSE's own identifier for the issue
    "company_name": str,
    "exchange": "NSE",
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
    return bool(os.environ.get("NSE_API_KEY"))


def _fetch_raw():
    """Replace with a real HTTP call once a data source is selected.
    Example (once wired up):
        import requests
        resp = requests.get(f"{base_url}/ipos", headers={"Authorization": f"Bearer {api_key}"}, timeout=10)
        resp.raise_for_status()
        return resp.json()
    """
    raise NotImplementedError(
        "NSE live data source not configured. Set NSE_API_KEY in .env once a "
        "data provider is selected, then implement _fetch_raw() in "
        "app/services/live_data/nse_service.py."
    )


def fetch():
    """Returns a list of normalized IPO dicts, or [] if not configured
    (never raises — sync_service treats an unconfigured provider as a no-op
    so the rest of the sync run isn't blocked)."""
    if not is_configured():
        current_app.logger.info("NSE live data skipped — NSE_API_KEY not set.")
        return []

    try:
        raw = _fetch_raw()
    except NotImplementedError as e:
        current_app.logger.warning(str(e))
        return []

    # TODO: normalize `raw` into the documented shape above once a real
    # data source is wired up.
    return []
