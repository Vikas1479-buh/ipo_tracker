from flask import Blueprint

ipo_bp = Blueprint("ipo", __name__, template_folder="../templates/ipo")

from app.ipo import routes  # noqa: E402,F401
