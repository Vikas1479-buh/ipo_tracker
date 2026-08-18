"""tests/test_database.py — pagination, filtering, and cross-model query tests."""

from datetime import date, timedelta

import pytest

from app.models import IPO, Bookmark, Subscription, ActivityLog
from tests.conftest import login


class TestIPOFiltering:
    """/ipo/ requires login (product decision), so log in before each test."""

    @pytest.fixture(autouse=True)
    def _login(self, client, regular_user):
        login(client, "user@test.com", "User@12345")

    def test_filter_by_sector(self, client, db, sample_ipo):
        other = IPO(company_name="Other Sector Co", sector="Healthcare", status="open")
        other.slug = other.generate_slug()
        db.session.add(other)
        db.session.commit()

        resp = client.get("/ipo/?sector=Technology")
        assert resp.status_code == 200
        assert b"1 IPO found" in resp.data  # only sample_ipo matches; ticker tape may still list others site-wide

    def test_filter_by_multiple_statuses(self, client, db, sample_ipo, listed_ipo):
        resp = client.get("/ipo/?status=open&status=listed")
        assert resp.status_code == 200
        assert b"Test Corp Industries" in resp.data
        assert b"Already Listed Co" in resp.data

    def test_search_by_company_name(self, client, sample_ipo):
        resp = client.get("/ipo/?q=Test Corp")
        assert b"Test Corp Industries" in resp.data

    def test_price_range_filter(self, client, db):
        cheap = IPO(company_name="Cheap Co", issue_price=50, status="open")
        cheap.slug = cheap.generate_slug()
        midrange = IPO(company_name="Midrange Co", issue_price=300, status="open")
        midrange.slug = midrange.generate_slug()
        pricey = IPO(company_name="Pricey Co", issue_price=800, status="open")
        pricey.slug = pricey.generate_slug()
        db.session.add_all([cheap, midrange, pricey])
        db.session.commit()

        resp = client.get("/ipo/?price_min=100&price_max=500")
        assert b"Midrange Co" in resp.data
        assert b"1 IPO found" in resp.data  # only midrange matches; ticker tape may still list others site-wide


class TestPagination:
    def test_ipo_list_pagination(self, client, db, regular_user):
        login(client, "user@test.com", "User@12345")
        for i in range(15):
            ipo = IPO(company_name=f"Paginated Co {i}", status="upcoming",
                      issue_open_date=date.today() + timedelta(days=i + 1))
            ipo.slug = ipo.generate_slug()
            db.session.add(ipo)
        db.session.commit()

        resp = client.get("/ipo/")
        assert resp.status_code == 200
        assert b"Paginated Co 0" in resp.data or b"Paginated Co 14" in resp.data  # page 1 has some results

        resp_page2 = client.get("/ipo/?page=2")
        assert resp_page2.status_code == 200

    def test_admin_ipo_pagination_route(self, client, admin_user, db):
        for i in range(25):
            ipo = IPO(company_name=f"Admin Page Co {i}", status="upcoming")
            ipo.slug = ipo.generate_slug()
            db.session.add(ipo)
        db.session.commit()

        login(client, "admin@test.com", "Admin@12345")
        resp = client.get("/admin/ipos?page=2")
        assert resp.status_code == 200


class TestJoinsAndAggregates:
    def test_bookmark_join_returns_correct_ipos(self, client, db, regular_user, sample_ipo, listed_ipo):
        db.session.add(Bookmark(user_id=regular_user.id, ipo_id=sample_ipo.id))
        db.session.commit()

        login(client, "user@test.com", "User@12345")
        resp = client.get("/dashboard/")
        assert resp.status_code == 200
        body = resp.data.decode()

        # Scope to the watchlist grid, since the site-wide ticker tape may
        # legitimately mention other IPOs elsewhere on the page.
        watchlist_start = body.find('class="watchlist-grid')
        watchlist_end = body.find("</div>", body.find("Recently Viewed"))
        watchlist_section = body[watchlist_start:watchlist_end]

        assert "Test Corp Industries" in watchlist_section
        assert "Already Listed Co" not in watchlist_section

    def test_subscription_overall_times_via_relationship(self, db, sample_ipo):
        db.session.add(Subscription(ipo_id=sample_ipo.id, day_number=1, overall_times=1.1))
        db.session.add(Subscription(ipo_id=sample_ipo.id, day_number=2, overall_times=2.2))
        db.session.commit()

        assert sample_ipo.subscriptions.count() == 2
        latest = sample_ipo.subscriptions.order_by(Subscription.day_number.desc()).first()
        assert float(latest.overall_times) == 2.2

    def test_activity_log_records_view(self, client, db, regular_user, sample_ipo):
        login(client, "user@test.com", "User@12345")
        client.get(f"/ipo/{sample_ipo.slug}")

        logs = ActivityLog.query.filter_by(user_id=regular_user.id, action="viewed").all()
        assert len(logs) == 1
        assert logs[0].ipo_id == sample_ipo.id


class TestCSVExport:
    def test_ipo_csv_export_returns_csv(self, client, sample_ipo, regular_user):
        login(client, "user@test.com", "User@12345")
        resp = client.get("/ipo/export.csv")
        assert resp.status_code == 200
        assert resp.mimetype == "text/csv"
        assert b"Test Corp Industries" in resp.data

    def test_admin_users_csv_export(self, client, admin_user):
        login(client, "admin@test.com", "Admin@12345")
        resp = client.get("/admin/export/users.csv")
        assert resp.status_code == 200
        assert resp.mimetype == "text/csv"


class TestIPODataRequiresLogin:
    """Product decision: IPO browse/search/detail/compare/calendar/analytics
    require login. Marketing pages (home/about/contact/faq/news) stay public."""

    def test_ipo_list_blocked_anonymously(self, client, sample_ipo):
        resp = client.get("/ipo/", follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]

    def test_ipo_detail_blocked_anonymously(self, client, sample_ipo):
        resp = client.get(f"/ipo/{sample_ipo.slug}", follow_redirects=False)
        assert resp.status_code == 302

    def test_ipo_compare_blocked_anonymously(self, client):
        resp = client.get("/ipo/compare", follow_redirects=False)
        assert resp.status_code == 302

    def test_ipo_calendar_blocked_anonymously(self, client):
        resp = client.get("/ipo/calendar", follow_redirects=False)
        assert resp.status_code == 302

    def test_ipo_analytics_blocked_anonymously(self, client):
        resp = client.get("/ipo/analytics", follow_redirects=False)
        assert resp.status_code == 302

    def test_marketing_pages_stay_public(self, client):
        for path in ["/", "/about", "/faq", "/contact", "/news"]:
            resp = client.get(path)
            assert resp.status_code == 200, f"{path} should stay public but returned {resp.status_code}"
