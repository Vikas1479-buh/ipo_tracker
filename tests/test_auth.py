"""tests/test_auth.py — registration, login, logout, password reset, email verification."""

from app.models import User
from tests.conftest import login


class TestRegistration:
    def test_register_creates_user(self, client, db):
        resp = client.post("/auth/register", data={
            "full_name": "New Investor",
            "email": "investor@test.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
        }, follow_redirects=True)

        assert resp.status_code == 200
        user = User.query.filter_by(email="investor@test.com").first()
        assert user is not None
        assert user.full_name == "New Investor"
        assert user.check_password("SecurePass123")
        assert user.email_verified is False
        assert user.email_verification_token is not None

    def test_register_duplicate_email_rejected(self, client, regular_user):
        resp = client.post("/auth/register", data={
            "full_name": "Duplicate",
            "email": regular_user.email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
        }, follow_redirects=True)

        assert resp.status_code == 200
        assert b"already exists" in resp.data

    def test_register_password_mismatch_rejected(self, client, db):
        resp = client.post("/auth/register", data={
            "full_name": "Mismatch",
            "email": "mismatch@test.com",
            "password": "SecurePass123",
            "confirm_password": "DifferentPass456",
        })
        assert User.query.filter_by(email="mismatch@test.com").first() is None
        assert resp.status_code == 200  # re-renders the form with validation errors


class TestLogin:
    def test_login_success(self, client, regular_user):
        resp = login(client, "user@test.com", "User@12345")
        assert resp.status_code == 200
        assert b"Welcome back" in resp.data

    def test_login_wrong_password(self, client, regular_user):
        resp = login(client, "user@test.com", "WrongPassword")
        assert b"Invalid email or password" in resp.data

    def test_login_nonexistent_user(self, client, db):
        resp = login(client, "ghost@test.com", "whatever123")
        assert b"Invalid email or password" in resp.data

    def test_login_suspended_account_blocked(self, client, db):
        user = User(full_name="Suspended", email="suspended@test.com", is_active_account=False)
        user.set_password("Pass12345")
        db.session.add(user)
        db.session.commit()

        resp = login(client, "suspended@test.com", "Pass12345")
        assert b"suspended" in resp.data.lower()

    def test_dashboard_requires_login(self, client):
        resp = client.get("/dashboard/", follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]


class TestLogout:
    def test_logout_clears_session(self, client, regular_user):
        login(client, "user@test.com", "User@12345")
        resp = client.get("/dashboard/")
        assert resp.status_code == 200  # logged in

        client.get("/auth/logout")
        resp = client.get("/dashboard/", follow_redirects=False)
        assert resp.status_code == 302  # redirected to login


class TestPasswordReset:
    def test_forgot_password_generates_token(self, client, regular_user, db):
        client.post("/auth/forgot-password", data={"email": "user@test.com"})
        db.session.refresh(regular_user)
        assert regular_user.reset_token is not None

    def test_forgot_password_unknown_email_no_leak(self, client, db):
        resp = client.post("/auth/forgot-password", data={"email": "unknown@test.com"}, follow_redirects=True)
        # Generic message regardless of whether the email exists
        assert b"a password reset link has been sent" in resp.data

    def test_reset_password_with_valid_token(self, client, regular_user, db):
        client.post("/auth/forgot-password", data={"email": "user@test.com"})
        db.session.refresh(regular_user)
        token = regular_user.reset_token

        resp = client.post(f"/auth/reset-password/{token}", data={
            "password": "BrandNewPass123", "confirm_password": "BrandNewPass123",
        }, follow_redirects=True)
        assert resp.status_code == 200

        db.session.refresh(regular_user)
        assert regular_user.check_password("BrandNewPass123")
        assert regular_user.reset_token is None

    def test_reset_password_invalid_token_rejected(self, client, db):
        resp = client.get("/auth/reset-password/not-a-real-token", follow_redirects=True)
        assert b"invalid or has expired" in resp.data


class TestEmailVerification:
    def test_verify_email_with_valid_token(self, client, db):
        user = User(full_name="Verify Me", email="verify@test.com", email_verification_token="tok123")
        user.set_password("Pass12345")
        db.session.add(user)
        db.session.commit()

        resp = client.get("/auth/verify-email/tok123", follow_redirects=True)
        assert resp.status_code == 200

        db.session.refresh(user)
        assert user.email_verified is True
        assert user.email_verification_token is None

    def test_verify_email_invalid_token(self, client, db):
        resp = client.get("/auth/verify-email/bogus-token", follow_redirects=True)
        assert b"invalid" in resp.data.lower()


class TestProfile:
    def test_profile_update(self, client, regular_user, db):
        login(client, "user@test.com", "User@12345")
        resp = client.post("/auth/profile", data={
            "full_name": "Updated Name",
            "email": "user@test.com",
            "notify_email": "y",
            "theme_preference": "dark",
        }, follow_redirects=True)
        assert resp.status_code == 200

        db.session.refresh(regular_user)
        assert regular_user.full_name == "Updated Name"
        assert regular_user.theme_preference == "dark"

    def test_change_password(self, client, regular_user, db):
        login(client, "user@test.com", "User@12345")
        resp = client.post("/auth/profile/change-password", data={
            "current_password": "User@12345",
            "new_password": "AnotherNewPass1",
            "confirm_password": "AnotherNewPass1",
        }, follow_redirects=True)
        assert resp.status_code == 200

        db.session.refresh(regular_user)
        assert regular_user.check_password("AnotherNewPass1")

    def test_change_password_wrong_current_rejected(self, client, regular_user, db):
        login(client, "user@test.com", "User@12345")
        client.post("/auth/profile/change-password", data={
            "current_password": "WrongCurrent",
            "new_password": "AnotherNewPass1",
            "confirm_password": "AnotherNewPass1",
        })
        db.session.refresh(regular_user)
        assert regular_user.check_password("User@12345")  # unchanged
