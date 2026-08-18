"""tests/test_models.py — unit tests for SQLAlchemy models."""

from datetime import date, timedelta

import pytest

from app.models import User, IPO, Bookmark, Subscription, NewsArticle, Review


class TestUserModel:
    def test_password_hashing(self, db):
        user = User(full_name="Jane Doe", email="jane@test.com")
        user.set_password("SuperSecret123")
        db.session.add(user)
        db.session.commit()

        assert user.password_hash != "SuperSecret123"
        assert user.check_password("SuperSecret123") is True
        assert user.check_password("WrongPassword") is False

    def test_is_admin_property(self, db):
        admin = User(full_name="Admin", email="a@test.com", role="admin")
        regular = User(full_name="Regular", email="r@test.com", role="user")
        assert admin.is_admin is True
        assert regular.is_admin is False

    def test_default_preferences(self, db):
        user = User(full_name="New User", email="new@test.com")
        user.set_password("pass12345")
        db.session.add(user)
        db.session.commit()

        assert user.notify_email is True
        assert user.theme_preference == "light"
        assert user.email_verified is False
        assert user.is_active_account is True


class TestIPOModel:
    def test_slug_generation_uniqueness(self, db):
        ipo1 = IPO(company_name="Acme Corp", status="upcoming")
        ipo1.slug = ipo1.generate_slug()
        db.session.add(ipo1)
        db.session.commit()
        assert ipo1.slug == "acme-corp"

        ipo2 = IPO(company_name="Acme Corp", status="upcoming")
        ipo2.slug = ipo2.generate_slug()
        db.session.add(ipo2)
        db.session.commit()
        assert ipo2.slug == "acme-corp-2"
        assert ipo1.slug != ipo2.slug

    def test_computed_status_upcoming(self, db):
        ipo = IPO(
            company_name="Future IPO", status="upcoming",
            issue_open_date=date.today() + timedelta(days=5),
            issue_close_date=date.today() + timedelta(days=8),
        )
        assert ipo.computed_status == "upcoming"

    def test_computed_status_open(self, db):
        ipo = IPO(
            company_name="Open IPO", status="upcoming",  # stale status field, should be overridden by dates
            issue_open_date=date.today() - timedelta(days=1),
            issue_close_date=date.today() + timedelta(days=1),
        )
        assert ipo.computed_status == "open"

    def test_computed_status_closed(self, db):
        ipo = IPO(
            company_name="Closed IPO", status="open",
            issue_open_date=date.today() - timedelta(days=10),
            issue_close_date=date.today() - timedelta(days=5),
        )
        assert ipo.computed_status == "closed"

    def test_computed_status_listed(self, db):
        ipo = IPO(
            company_name="Listed IPO", status="closed",
            issue_open_date=date.today() - timedelta(days=40),
            issue_close_date=date.today() - timedelta(days=37),
            listing_date=date.today() - timedelta(days=30),
        )
        assert ipo.computed_status == "listed"

    def test_pros_cons_list_parsing(self, db):
        ipo = IPO(
            company_name="Parsed Co",
            pros="Strong fundamentals\nGood management\n",
            cons="High valuation\n\nCompetitive market",
        )
        assert ipo.pros_list == ["Strong fundamentals", "Good management"]
        assert ipo.cons_list == ["High valuation", "Competitive market"]

    def test_pros_list_empty_when_none(self, db):
        ipo = IPO(company_name="Empty Co")
        assert ipo.pros_list == []
        assert ipo.cons_list == []
        assert ipo.objects_list == []

    def test_overall_subscription_none_when_no_data(self, db, sample_ipo):
        assert sample_ipo.overall_subscription is None

    def test_overall_subscription_returns_latest(self, db, sample_ipo):
        db.session.add(Subscription(ipo_id=sample_ipo.id, day_number=1, overall_times=1.5))
        db.session.add(Subscription(ipo_id=sample_ipo.id, day_number=2, overall_times=3.2))
        db.session.commit()
        assert float(sample_ipo.overall_subscription) == 3.2

    def test_latest_financial_none_when_no_data(self, db, sample_ipo):
        assert sample_ipo.latest_financial is None


class TestNewsArticleModel:
    def test_slug_generation(self, db):
        article = NewsArticle(title="Big IPO News Today", category="General", summary="Summary")
        article.slug = article.generate_slug()
        db.session.add(article)
        db.session.commit()
        assert article.slug == "big-ipo-news-today"

    def test_slug_uniqueness(self, db):
        a1 = NewsArticle(title="Same Title", category="General", summary="s1")
        a1.slug = a1.generate_slug()
        db.session.add(a1)
        db.session.commit()

        a2 = NewsArticle(title="Same Title", category="General", summary="s2")
        a2.slug = a2.generate_slug()
        db.session.add(a2)
        db.session.commit()

        assert a1.slug != a2.slug


class TestCascadeDeletes:
    def test_deleting_ipo_removes_subscriptions(self, db, sample_ipo):
        sub = Subscription(ipo_id=sample_ipo.id, day_number=1, overall_times=2.0)
        db.session.add(sub)
        db.session.commit()
        sub_id = sub.id

        db.session.delete(sample_ipo)
        db.session.commit()

        assert db.session.get(Subscription, sub_id) is None

    def test_deleting_ipo_removes_bookmarks(self, db, sample_ipo, regular_user):
        bookmark = Bookmark(user_id=regular_user.id, ipo_id=sample_ipo.id)
        db.session.add(bookmark)
        db.session.commit()
        bookmark_id = bookmark.id

        db.session.delete(sample_ipo)
        db.session.commit()

        assert db.session.get(Bookmark, bookmark_id) is None

    def test_deleting_user_removes_their_bookmarks(self, db, sample_ipo, regular_user):
        bookmark = Bookmark(user_id=regular_user.id, ipo_id=sample_ipo.id)
        db.session.add(bookmark)
        db.session.commit()
        bookmark_id = bookmark.id

        db.session.delete(regular_user)
        db.session.commit()

        assert db.session.get(Bookmark, bookmark_id) is None

    def test_bookmark_unique_constraint(self, db, sample_ipo, regular_user):
        db.session.add(Bookmark(user_id=regular_user.id, ipo_id=sample_ipo.id))
        db.session.commit()

        db.session.add(Bookmark(user_id=regular_user.id, ipo_id=sample_ipo.id))
        with pytest.raises(Exception):
            db.session.commit()
        db.session.rollback()
