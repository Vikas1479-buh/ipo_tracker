"""
app/models.py
SQLAlchemy models: User, IPO, Subscription, Bookmark, Review, Notification, ActivityLog.
"""

from datetime import datetime, date
from flask_login import UserMixin
from slugify import slugify

from app.extensions import db, bcrypt, login_manager


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user", nullable=False)  # 'user' | 'admin'
    avatar_url = db.Column(db.String(255))
    is_active_account = db.Column(db.Boolean, default=True)
    reset_token = db.Column(db.String(255), nullable=True)
    reset_token_expiry = db.Column(db.DateTime, nullable=True)

    # Email verification (Phase 6)
    email_verified = db.Column(db.Boolean, default=False, nullable=False)
    email_verification_token = db.Column(db.String(255), nullable=True)

    # Preferences (Phase 3: dashboard/profile settings)
    notify_email = db.Column(db.Boolean, default=True, nullable=False)          # email reminders opt-in
    theme_preference = db.Column(db.String(10), default="light", nullable=False)  # 'light' | 'dark'

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    bookmarks = db.relationship("Bookmark", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    reviews = db.relationship("Review", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    activity_logs = db.relationship("ActivityLog", backref="user", lazy="dynamic", cascade="all, delete-orphan")

    def set_password(self, raw_password):
        self.password_hash = bcrypt.generate_password_hash(raw_password).decode("utf-8")

    def check_password(self, raw_password):
        return bcrypt.check_password_hash(self.password_hash, raw_password)

    @property
    def is_admin(self):
        return self.role == "admin"

    def __repr__(self):
        return f"<User {self.email}>"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------------------------------------------------------------------
# IPO
# ---------------------------------------------------------------------------
class IPO(db.Model):
    __tablename__ = "ipos"

    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(150), nullable=False, index=True)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    logo_url = db.Column(db.String(255))
    sector = db.Column(db.String(80), index=True)
    exchange = db.Column(db.String(10))          # NSE | BSE | NSE,BSE
    ipo_type = db.Column(db.String(20))           # Mainboard | SME

    issue_open_date = db.Column(db.Date)
    issue_close_date = db.Column(db.Date)
    listing_date = db.Column(db.Date)

    price_band_low = db.Column(db.Numeric(10, 2))
    price_band_high = db.Column(db.Numeric(10, 2))
    issue_price = db.Column(db.Numeric(10, 2))
    face_value = db.Column(db.Numeric(10, 2))
    lot_size = db.Column(db.Integer)
    min_investment = db.Column(db.Numeric(14, 2))
    max_investment = db.Column(db.Numeric(14, 2))

    issue_size_cr = db.Column(db.Numeric(14, 2))          # in Crores
    fresh_issue_cr = db.Column(db.Numeric(14, 2))
    offer_for_sale_cr = db.Column(db.Numeric(14, 2))

    retail_quota_pct = db.Column(db.Numeric(5, 2))
    qib_quota_pct = db.Column(db.Numeric(5, 2))
    nii_quota_pct = db.Column(db.Numeric(5, 2))

    registrar = db.Column(db.String(150))
    lead_manager = db.Column(db.String(200))

    description = db.Column(db.Text)
    pros = db.Column(db.Text)              # newline separated bullet points
    cons = db.Column(db.Text)
    objects_of_issue = db.Column(db.Text)

    status = db.Column(db.String(20), default="upcoming", index=True)
    # upcoming | open | closed | listed

    gmp = db.Column(db.Numeric(10, 2), default=0)                # Grey Market Premium ₹
    expected_listing_price = db.Column(db.Numeric(10, 2))
    listing_gain_pct = db.Column(db.Numeric(6, 2))
    current_market_price = db.Column(db.Numeric(10, 2))

    prospectus_url = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    subscriptions = db.relationship("Subscription", backref="ipo", lazy="dynamic", cascade="all, delete-orphan")
    financials = db.relationship("FinancialStatement", backref="ipo", lazy="dynamic",
                                  cascade="all, delete-orphan", order_by="FinancialStatement.fiscal_year.desc()")
    bookmarks = db.relationship("Bookmark", backref="ipo", lazy="dynamic", cascade="all, delete-orphan")
    reviews = db.relationship("Review", backref="ipo", lazy="dynamic", cascade="all, delete-orphan")

    def generate_slug(self):
        base = slugify(self.company_name)
        candidate = base
        i = 1
        while IPO.query.filter(IPO.slug == candidate, IPO.id != (self.id or -1)).first():
            i += 1
            candidate = f"{base}-{i}"
        return candidate

    @property
    def pros_list(self):
        return [p.strip() for p in (self.pros or "").split("\n") if p.strip()]

    @property
    def cons_list(self):
        return [c.strip() for c in (self.cons or "").split("\n") if c.strip()]

    @property
    def objects_list(self):
        return [o.strip() for o in (self.objects_of_issue or "").split("\n") if o.strip()]

    @property
    def computed_status(self):
        """Derive live status from today's date vs. IPO dates."""
        today = date.today()
        if self.listing_date and today >= self.listing_date:
            return "listed"
        if self.issue_open_date and self.issue_close_date:
            if self.issue_open_date <= today <= self.issue_close_date:
                return "open"
            if today < self.issue_open_date:
                return "upcoming"
            if today > self.issue_close_date:
                return "closed"
        return self.status or "upcoming"

    @property
    def overall_subscription(self):
        latest = self.subscriptions.order_by(Subscription.recorded_at.desc()).first()
        return latest.overall_times if latest else None

    @property
    def latest_financial(self):
        return self.financials.first()  # already ordered by fiscal_year desc via relationship

    def __repr__(self):
        return f"<IPO {self.company_name}>"


# ---------------------------------------------------------------------------
# Subscription (per-day / per-category subscription snapshot)
# ---------------------------------------------------------------------------
class Subscription(db.Model):
    __tablename__ = "subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    ipo_id = db.Column(db.Integer, db.ForeignKey("ipos.id"), nullable=False)

    day_number = db.Column(db.Integer, default=1)          # Day 1, 2, 3 of bidding
    retail_times = db.Column(db.Numeric(8, 2), default=0)
    qib_times = db.Column(db.Numeric(8, 2), default=0)
    nii_times = db.Column(db.Numeric(8, 2), default=0)
    overall_times = db.Column(db.Numeric(8, 2), default=0)

    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Subscription IPO#{self.ipo_id} Day{self.day_number}>"


# ---------------------------------------------------------------------------
# FinancialStatement (year-wise financials shown on the IPO detail page)
# ---------------------------------------------------------------------------
class FinancialStatement(db.Model):
    __tablename__ = "financial_statements"

    id = db.Column(db.Integer, primary_key=True)
    ipo_id = db.Column(db.Integer, db.ForeignKey("ipos.id"), nullable=False)

    fiscal_year = db.Column(db.String(10), nullable=False)   # e.g. "FY24", "FY23"

    revenue_cr = db.Column(db.Numeric(14, 2))          # ₹ Crores
    profit_cr = db.Column(db.Numeric(14, 2))
    assets_cr = db.Column(db.Numeric(14, 2))
    net_worth_cr = db.Column(db.Numeric(14, 2))
    borrowings_cr = db.Column(db.Numeric(14, 2))
    cash_flow_cr = db.Column(db.Numeric(14, 2))

    eps = db.Column(db.Numeric(8, 2))               # Earnings Per Share (₹)
    pe_ratio = db.Column(db.Numeric(8, 2))           # Price-to-Earnings
    roe_pct = db.Column(db.Numeric(6, 2))             # Return on Equity %
    roce_pct = db.Column(db.Numeric(6, 2))            # Return on Capital Employed %
    dividend_pct = db.Column(db.Numeric(6, 2))        # Dividend %/payout

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<FinancialStatement IPO#{self.ipo_id} {self.fiscal_year}>"


# ---------------------------------------------------------------------------
# NewsArticle (IPO news module)
# ---------------------------------------------------------------------------
class NewsArticle(db.Model):
    __tablename__ = "news_articles"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(230), unique=True, nullable=False, index=True)
    category = db.Column(db.String(50), default="General", index=True)
    # e.g. 'Market Update', 'Listing', 'GMP', 'Regulatory', 'General'
    summary = db.Column(db.String(300))
    content = db.Column(db.Text)
    ipo_id = db.Column(db.Integer, db.ForeignKey("ipos.id"), nullable=True)
    is_trending = db.Column(db.Boolean, default=False)
    published_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    ipo = db.relationship("IPO")

    def generate_slug(self):
        base = slugify(self.title)
        candidate = base
        i = 1
        while NewsArticle.query.filter(NewsArticle.slug == candidate, NewsArticle.id != (self.id or -1)).first():
            i += 1
            candidate = f"{base}-{i}"
        return candidate

    def __repr__(self):
        return f"<NewsArticle {self.title}>"


# ---------------------------------------------------------------------------
# Category (managed pick-list, currently used for news categories)
# ---------------------------------------------------------------------------
class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    category_type = db.Column(db.String(20), default="news")  # 'news' | 'ipo_sector'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Category {self.name}>"


# ---------------------------------------------------------------------------
# AuditLog (admin action trail — who did what, to what, when)
# ---------------------------------------------------------------------------
class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(50), nullable=False)     # 'create' | 'update' | 'delete' | 'role_change' | ...
    target_type = db.Column(db.String(50), nullable=False)  # 'IPO' | 'User' | 'NewsArticle' | ...
    target_id = db.Column(db.Integer, nullable=True)
    target_label = db.Column(db.String(200))              # human-readable snapshot (e.g. company name)
    details = db.Column(db.String(500))
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    actor = db.relationship("User")

    def __repr__(self):
        return f"<AuditLog {self.action} {self.target_type}#{self.target_id}>"


# ---------------------------------------------------------------------------
# Bookmark / Watchlist
# ---------------------------------------------------------------------------
class Bookmark(db.Model):
    __tablename__ = "bookmarks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    ipo_id = db.Column(db.Integer, db.ForeignKey("ipos.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "ipo_id", name="uq_user_ipo_bookmark"),)


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------
class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    ipo_id = db.Column(db.Integer, db.ForeignKey("ipos.id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)   # 1-5
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Notification
# ---------------------------------------------------------------------------
class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    ipo_id = db.Column(db.Integer, db.ForeignKey("ipos.id"), nullable=True)
    notif_type = db.Column(db.String(20), default="info")  # 'opening' | 'closing' | 'listing' | 'watchlist' | 'news' | 'info'
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.String(500))
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ipo = db.relationship("IPO")


# ---------------------------------------------------------------------------
# ActivityLog (recently viewed IPOs, actions)
# ---------------------------------------------------------------------------
class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    ipo_id = db.Column(db.Integer, db.ForeignKey("ipos.id"), nullable=True)
    action = db.Column(db.String(50))   # 'viewed' | 'bookmarked' | 'applied'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ipo = db.relationship("IPO")
