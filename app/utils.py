"""app/utils.py — shared helpers: file uploads, decorators, formatting."""

import os
import secrets
from functools import wraps
from flask import current_app, abort, flash, redirect, url_for
from flask_login import current_user
from werkzeug.utils import secure_filename


def allowed_file(filename, allowed_set=None):
    allowed_set = allowed_set or current_app.config["ALLOWED_EXTENSIONS"]
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_set


def save_upload(file_storage, subfolder=""):
    """Save an uploaded file with a randomized secure filename. Returns the relative URL path."""
    if not file_storage or file_storage.filename == "":
        return None
    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
    random_name = f"{secrets.token_hex(8)}.{ext}" if ext else secrets.token_hex(8)

    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, random_name)
    file_storage.save(filepath)

    rel_path = f"images/uploads/{subfolder}/{random_name}" if subfolder else f"images/uploads/{random_name}"
    return rel_path


def admin_required(f):
    """Restrict a route to admin users only (401/403 on failure)."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated


def format_currency_cr(value):
    """Format a decimal as Indian-style crore currency, e.g. ₹1,234.50 Cr."""
    if value is None:
        return "-"
    return f"₹{value:,.2f} Cr"


def format_inr(value):
    if value is None:
        return "-"
    return f"₹{value:,.2f}"


def log_activity(user_id, ipo_id, action):
    from app.extensions import db
    from app.models import ActivityLog
    entry = ActivityLog(user_id=user_id, ipo_id=ipo_id, action=action)
    db.session.add(entry)
    db.session.commit()


def log_audit(actor_id, action, target_type, target_id=None, target_label=None, details=None):
    """Record an admin action to the audit trail (app/models.py: AuditLog).

    Call this from admin routes right before/after committing the underlying
    change, e.g. log_audit(current_user.id, 'delete', 'IPO', ipo.id, ipo.company_name).
    """
    from flask import request
    from app.extensions import db
    from app.models import AuditLog

    entry = AuditLog(
        actor_id=actor_id, action=action, target_type=target_type,
        target_id=target_id, target_label=target_label, details=details,
        ip_address=request.remote_addr if request else None,
    )
    db.session.add(entry)
    db.session.commit()
