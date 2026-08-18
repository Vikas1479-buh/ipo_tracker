"""
app/services/live_data/news_service.py

Stub for pulling IPO-related news from an external feed (a financial news
API, RSS aggregator, etc.) to auto-populate app.models.NewsArticle.

Expected normalized dict shape (one per article):
  {
    "source": "news",
    "title": str,
    "summary": str,
    "content": str | None,
    "category": str,             # mapped to the closest managed Category if possible
    "company_name": str | None,   # used to link to an IPO via fuzzy match, if applicable
    "published_at": "YYYY-MM-DDTHH:MM:SS",
  }
"""

import os
from flask import current_app


def is_configured():
    return bool(os.environ.get("NEWS_API_KEY"))


def _fetch_raw():
    raise NotImplementedError(
        "News live data source not configured. Set NEWS_API_KEY in .env once a "
        "data provider is selected, then implement _fetch_raw() in "
        "app/services/live_data/news_service.py."
    )


def fetch():
    if not is_configured():
        current_app.logger.info("News live data skipped — NEWS_API_KEY not set.")
        return []

    try:
        raw = _fetch_raw()
    except NotImplementedError as e:
        current_app.logger.warning(str(e))
        return []

    # TODO: normalize `raw` into the documented shape above.
    return []
