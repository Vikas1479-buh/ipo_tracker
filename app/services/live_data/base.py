"""
app/services/live_data/base.py

Defines the common contract every live-data provider module follows, so the
sync orchestrator (sync_service.py) can treat NSE, BSE, GMP, news, and
subscription sources interchangeably, and new providers can be dropped in
without touching the orchestrator.

Every provider module (nse_service, bse_service, gmp_service, news_service,
subscription_service, listing_service) exposes a single function:

    fetch() -> list[dict]

...where each dict uses normalized keys matching the fields the sync service
knows how to merge into the database (see sync_service.SYNC_FIELD_MAP).

This is intentionally a *stub layer*: no network calls are made yet. Each
module documents exactly where a real HTTP client call would go, what the
expected response shape is, and what normalization is needed. When you're
ready to go live, implement `_fetch_raw()` in the relevant module and leave
`fetch()` untouched — it already handles the interface contract.
"""

from abc import ABC, abstractmethod


class LiveDataProvider(ABC):
    """Optional class-based alternative to the simple fetch() function
    pattern, useful if a provider needs to hold state (auth tokens, session
    cookies, rate-limit counters) across calls."""

    name = "unnamed-provider"

    @abstractmethod
    def fetch(self):
        """Return a list of normalized dicts. See individual provider
        modules for the exact keys expected for that data type."""
        raise NotImplementedError

    def is_configured(self):
        """Override to check for required API keys/credentials before
        fetch() is called. Return False to make sync_service skip this
        provider gracefully instead of raising."""
        return False
