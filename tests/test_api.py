"""tests/test_api.py — REST API tests: auth requirements, CRUD, search."""

import json

import pytest

from tests.conftest import login


class TestReadEndpointsRequireLogin:
    """IPO data reads are gated behind login (product decision: browse/search/
    detail data should not be visible to anonymous visitors)."""

    def test_get_ipos_list_requires_login(self, client, sample_ipo):
        resp = client.get("/api/ipos", follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]

    def test_get_single_ipo_requires_login(self, client, sample_ipo):
        resp = client.get(f"/api/ipo/{sample_ipo.id}", follow_redirects=False)
        assert resp.status_code == 302

    def test_search_requires_login(self, client, sample_ipo):
        resp = client.get("/api/search?q=Test", follow_redirects=False)
        assert resp.status_code == 302


class TestReadEndpointsAsLoggedInUser:
    @pytest.fixture(autouse=True)
    def _login(self, client, regular_user):
        login(client, "user@test.com", "User@12345")

    def test_get_ipos_list(self, client, sample_ipo):
        resp = client.get("/api/ipos")
        data = json.loads(resp.data)
        assert resp.status_code == 200
        assert data["success"] is True
        assert data["total"] == 1
        assert data["data"][0]["company_name"] == "Test Corp Industries"

    def test_get_ipos_filter_by_status(self, client, sample_ipo, listed_ipo):
        resp = client.get("/api/ipos?status=listed")
        data = json.loads(resp.data)
        assert data["total"] == 1
        assert data["data"][0]["company_name"] == "Already Listed Co"

    def test_get_single_ipo(self, client, sample_ipo):
        resp = client.get(f"/api/ipo/{sample_ipo.id}")
        data = json.loads(resp.data)
        assert resp.status_code == 200
        assert data["data"]["company_name"] == "Test Corp Industries"
        assert "pros" in data["data"]  # detailed=True fields present

    def test_get_single_ipo_not_found(self, client, db):
        resp = client.get("/api/ipo/99999")
        assert resp.status_code == 404
        data = json.loads(resp.data)
        assert data["success"] is False

    def test_search_endpoint(self, client, sample_ipo):
        resp = client.get("/api/search?q=Test Corp")
        data = json.loads(resp.data)
        assert data["success"] is True
        assert data["count"] == 1

    def test_search_no_match(self, client, sample_ipo):
        resp = client.get("/api/search?q=Nonexistent Company XYZ")
        data = json.loads(resp.data)
        assert data["count"] == 0


class TestProtectedWriteEndpoints:
    def test_create_ipo_requires_login(self, client, db):
        resp = client.post("/api/ipo", json={"company_name": "Unauthorized Co"})
        assert resp.status_code in (302, 401)  # login_required redirects by default

    def test_create_ipo_requires_admin(self, client, regular_user):
        login(client, "user@test.com", "User@12345")
        resp = client.post("/api/ipo", json={"company_name": "Should Fail"})
        assert resp.status_code == 403

    def test_create_ipo_as_admin(self, client, admin_user, db):
        login(client, "admin@test.com", "Admin@12345")
        resp = client.post("/api/ipo", json={"company_name": "Admin Created Co", "sector": "Tech"})
        assert resp.status_code == 201
        data = json.loads(resp.data)
        assert data["data"]["company_name"] == "Admin Created Co"

    def test_update_ipo_as_admin(self, client, admin_user, sample_ipo, db):
        login(client, "admin@test.com", "Admin@12345")
        resp = client.put(f"/api/ipo/{sample_ipo.id}", json={"gmp": 99})
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert float(data["data"]["gmp"]) == 99.0

    def test_update_ipo_requires_admin(self, client, regular_user, sample_ipo):
        login(client, "user@test.com", "User@12345")
        resp = client.put(f"/api/ipo/{sample_ipo.id}", json={"gmp": 999})
        assert resp.status_code == 403

    def test_delete_ipo_as_admin(self, client, admin_user, sample_ipo, db):
        login(client, "admin@test.com", "Admin@12345")
        resp = client.delete(f"/api/ipo/{sample_ipo.id}")
        assert resp.status_code == 200

        from app.models import IPO
        assert db.session.get(IPO, sample_ipo.id) is None

    def test_delete_ipo_requires_admin(self, client, regular_user, sample_ipo):
        login(client, "user@test.com", "User@12345")
        resp = client.delete(f"/api/ipo/{sample_ipo.id}")
        assert resp.status_code == 403


class TestDashboardEndpoint:
    def test_dashboard_requires_login(self, client, db):
        resp = client.get("/api/dashboard")
        assert resp.status_code in (302, 401)

    def test_dashboard_returns_bookmarks(self, client, regular_user, sample_ipo, db):
        from app.models import Bookmark
        db.session.add(Bookmark(user_id=regular_user.id, ipo_id=sample_ipo.id))
        db.session.commit()

        login(client, "user@test.com", "User@12345")
        resp = client.get("/api/dashboard")
        data = json.loads(resp.data)
        assert resp.status_code == 200
        assert data["data"]["bookmarked_count"] == 1
