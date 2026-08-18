"""Centralized extension instances, initialized in app/__init__.py to avoid circular imports."""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from flask_bcrypt import Bcrypt
from flask_mail import Mail
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()
bcrypt = Bcrypt()
mail = Mail()

# In-memory by default (fine for a single dev/small-scale process). For
# production with multiple workers, point both at Redis — see config.py's
# RATELIMIT_STORAGE_URI / CACHE_REDIS_URL notes.
limiter = Limiter(key_func=get_remote_address, default_limits=["200 per hour"])
cache = Cache()
