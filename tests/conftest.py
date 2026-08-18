"""
tests/conftest.py — shared pytest fixtures for the IPO Ledger test suite.

Uses the 'testing' config (in-memory SQLite, CSRF disabled, rate limiting
disabled) so tests run fast and in isolation from any real database.
"""

from datetime import date, timedelta

import pytest

from app import create_app
from app.extensions import db as _db
from app.models import User, IPO, Bookmark, Subscription, NewsArticle


@pytest.fixture()
def app():
    """A fresh Flask app + in-memory database for each test function."""
    application = create_app("testing")

    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db(app):
    return _db


@pytest.fixture()
def admin_user(db):
    user = User(full_name="Admin User", email="admin@test.com", role="admin", email_verified=True)
    user.set_password("Admin@12345")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def regular_user(db):
    user = User(full_name="Regular User", email="user@test.com", role="user", email_verified=True)
    user.set_password("User@12345")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def sample_ipo(db):
    ipo = IPO(
        company_name="Test Corp Industries",
        sector="Technology",
        exchange="NSE",
        ipo_type="Mainboard",
        status="open",
        issue_open_date=date.today() - timedelta(days=1),
        issue_close_date=date.today() + timedelta(days=2),
        price_band_low=100,
        price_band_high=110,
        issue_price=None,
        lot_size=50,
        min_investment=5000,
        issue_size_cr=500,
        gmp=15,
    )
    ipo.slug = ipo.generate_slug()
    db.session.add(ipo)
    db.session.commit()
    return ipo


@pytest.fixture()
def listed_ipo(db):
    ipo = IPO(
        company_name="Already Listed Co",
        sector="Finance",
        exchange="BSE",
        ipo_type="Mainboard",
        status="listed",
        issue_open_date=date.today() - timedelta(days=40),
        issue_close_date=date.today() - timedelta(days=37),
        listing_date=date.today() - timedelta(days=32),
        issue_price=100,
        listing_gain_pct=12.5,
    )
    ipo.slug = ipo.generate_slug()
    db.session.add(ipo)
    db.session.commit()
    return ipo


def login(client, email, password):
    return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=True)
