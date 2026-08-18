"""app/__init__.py — application factory."""

import os
from flask import Flask, render_template

from config import config
from app.extensions import db, migrate, login_manager, csrf, bcrypt, mail, limiter, cache


def create_app(config_name=None):
    app = Flask(__name__)

    config_name = config_name or os.environ.get("FLASK_ENV", "default")
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)
    limiter.init_app(app)
    cache.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "info"

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    register_blueprints(app)
    register_error_handlers(app)
    register_template_filters(app)
    register_shell_context(app)

    from app.services.live_data.scheduler import init_scheduler
    init_scheduler(app)

    return app


def register_blueprints(app):
    from app.auth import auth_bp
    from app.main import main_bp
    from app.ipo import ipo_bp
    from app.dashboard import dashboard_bp
    from app.admin import admin_bp
    from app.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(ipo_bp, url_prefix="/ipo")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_bp, url_prefix="/api")

    csrf.exempt(api_bp)


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(429)
    def rate_limit_error(error):
        return render_template("errors/429.html"), 429

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def register_template_filters(app):
    from app.utils import format_currency_cr, format_inr

    app.jinja_env.filters["cr"] = format_currency_cr
    app.jinja_env.filters["inr"] = format_inr

    @app.context_processor
    def inject_globals():
        from datetime import datetime
        from app.models import IPO
        ticker_ipos = IPO.query.order_by(IPO.updated_at.desc()).limit(12).all()
        return {"current_year": datetime.utcnow().year, "ticker_ipos": ticker_ipos}


def register_shell_context(app):
    @app.shell_context_processor
    def make_shell_context():
        from app.models import (User, IPO, Subscription, Bookmark, Review, Notification, ActivityLog,
                                 FinancialStatement, NewsArticle, Category, AuditLog)
        return {
            "db": db, "User": User, "IPO": IPO, "Subscription": Subscription,
            "Bookmark": Bookmark, "Review": Review, "Notification": Notification,
            "ActivityLog": ActivityLog, "FinancialStatement": FinancialStatement, "NewsArticle": NewsArticle,
            "Category": Category, "AuditLog": AuditLog,
        }

    @app.cli.command("check-notifications")
    def check_notifications():
        """Scan for IPOs opening/closing/listing today and notify watchers.

        Run manually with `flask check-notifications`, or schedule it via
        OS cron / a hosting platform's scheduled-job feature, e.g.:
            0 8 * * * cd /path/to/app && flask check-notifications
        """
        from app.services.notification_service import check_and_notify_watchlist_events
        summary = check_and_notify_watchlist_events()
        print(f"Notifications sent — opening: {summary['opening']}, "
              f"closing: {summary['closing']}, listing: {summary['listing']}")

    @app.cli.command("sync-live-data")
    def sync_live_data():
        """Run all live-data provider syncs (NSE/BSE/GMP/subscription/listing).

        No-ops safely for any provider that hasn't been configured yet (see
        app/services/live_data/*_service.py for how to wire up a real source).
        Run manually with `flask sync-live-data`, or schedule via cron:
            */30 * * * * cd /path/to/app && flask sync-live-data
        """
        from app.services.live_data.sync_service import run_full_sync
        summary = run_full_sync()
        print(f"Live data sync complete: {summary}")
