"""app/admin/routes.py — admin panel: IPO/news/category CRUD, user management,
audit logs, data export, dashboard stats.
"""

import csv
import io

from flask import render_template, redirect, url_for, flash, request, current_app, Response
from flask_login import login_required, current_user
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app.admin import admin_bp
from app.extensions import db
from app.models import IPO, User, Subscription, FinancialStatement, NewsArticle, Category, AuditLog
from app.forms import IPOForm, NewsForm
from app.utils import admin_required, save_upload, log_audit


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    total_ipos = IPO.query.count()
    total_users = User.query.count()
    open_count = IPO.query.filter_by(status="open").count()
    upcoming_count = IPO.query.filter_by(status="upcoming").count()
    avg_gain = db.session.query(func.avg(IPO.listing_gain_pct)).scalar() or 0

    recent_ipos = IPO.query.order_by(IPO.created_at.desc()).limit(8).all()
    recent_activity = (
        AuditLog.query.options(joinedload(AuditLog.actor))  # avoid N+1 on log.actor.full_name in the template
        .order_by(AuditLog.created_at.desc())
        .limit(6)
        .all()
    )

    status_counts = dict(db.session.query(IPO.status, func.count(IPO.id)).group_by(IPO.status).all())

    return render_template(
        "admin/dashboard.html",
        total_ipos=total_ipos,
        total_users=total_users,
        open_count=open_count,
        upcoming_count=upcoming_count,
        avg_gain=round(float(avg_gain), 2),
        recent_ipos=recent_ipos,
        recent_activity=recent_activity,
        status_counts=status_counts,
    )


# ---------------------------------------------------------------------------
# IPO management
# ---------------------------------------------------------------------------
@admin_bp.route("/ipos")
@login_required
@admin_required
def manage_ipos():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["ADMIN_ITEMS_PER_PAGE"]
    pagination = IPO.query.order_by(IPO.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return render_template("admin/ipo_list.html", ipos=pagination.items, pagination=pagination)


@admin_bp.route("/ipos/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_ipo():
    form = IPOForm()
    if form.validate_on_submit():
        ipo_obj = IPO()
        _populate_ipo_from_form(ipo_obj, form)
        ipo_obj.slug = ipo_obj.generate_slug()

        db.session.add(ipo_obj)
        db.session.commit()
        log_audit(current_user.id, "create", "IPO", ipo_obj.id, ipo_obj.company_name)
        flash(f"{ipo_obj.company_name} added successfully.", "success")
        return redirect(url_for("admin.manage_ipos"))

    return render_template("admin/ipo_form.html", form=form, mode="add")


@admin_bp.route("/quick-add-ipo", methods=["GET", "POST"])
@login_required
@admin_required
def quick_add_ipo():
    """Standalone full-width page for quickly adding a new IPO (no sidebar)."""
    form = IPOForm()
    if form.validate_on_submit():
        ipo_obj = IPO()
        _populate_ipo_from_form(ipo_obj, form)
        ipo_obj.slug = ipo_obj.generate_slug()

        db.session.add(ipo_obj)
        db.session.commit()
        log_audit(current_user.id, "create", "IPO", ipo_obj.id, ipo_obj.company_name)
        flash(f"{ipo_obj.company_name} added successfully.", "success")
        return redirect(url_for("admin.manage_ipos"))

    return render_template("admin/quick_add_ipo.html", form=form)


@admin_bp.route("/ipos/<int:ipo_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_ipo(ipo_id):
    ipo_obj = IPO.query.get_or_404(ipo_id)
    form = IPOForm(obj=ipo_obj)

    if form.validate_on_submit():
        _populate_ipo_from_form(ipo_obj, form)
        db.session.commit()
        log_audit(current_user.id, "update", "IPO", ipo_obj.id, ipo_obj.company_name)
        flash(f"{ipo_obj.company_name} updated successfully.", "success")
        return redirect(url_for("admin.manage_ipos"))

    return render_template("admin/ipo_form.html", form=form, mode="edit", ipo=ipo_obj)


@admin_bp.route("/ipos/<int:ipo_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_ipo(ipo_id):
    ipo_obj = IPO.query.get_or_404(ipo_id)
    name = ipo_obj.company_name
    db.session.delete(ipo_obj)
    db.session.commit()
    log_audit(current_user.id, "delete", "IPO", ipo_id, name)
    flash(f"{name} deleted.", "info")
    return redirect(url_for("admin.manage_ipos"))


@admin_bp.route("/ipos/<int:ipo_id>/subscription/add", methods=["POST"])
@login_required
@admin_required
def add_subscription(ipo_id):
    ipo_obj = IPO.query.get_or_404(ipo_id)
    sub = Subscription(
        ipo_id=ipo_obj.id,
        day_number=request.form.get("day_number", type=int, default=1),
        retail_times=request.form.get("retail_times", type=float, default=0),
        qib_times=request.form.get("qib_times", type=float, default=0),
        nii_times=request.form.get("nii_times", type=float, default=0),
        overall_times=request.form.get("overall_times", type=float, default=0),
    )
    db.session.add(sub)
    db.session.commit()
    log_audit(current_user.id, "create", "Subscription", sub.id, ipo_obj.company_name, f"Day {sub.day_number}")
    flash("Subscription data added.", "success")
    return redirect(url_for("admin.edit_ipo", ipo_id=ipo_id))


@admin_bp.route("/ipos/<int:ipo_id>/financials/add", methods=["POST"])
@login_required
@admin_required
def add_financial(ipo_id):
    ipo_obj = IPO.query.get_or_404(ipo_id)
    fs = FinancialStatement(
        ipo_id=ipo_obj.id,
        fiscal_year=request.form.get("fiscal_year", "").strip() or "FY—",
        revenue_cr=request.form.get("revenue_cr", type=float),
        profit_cr=request.form.get("profit_cr", type=float),
        assets_cr=request.form.get("assets_cr", type=float),
        net_worth_cr=request.form.get("net_worth_cr", type=float),
        borrowings_cr=request.form.get("borrowings_cr", type=float),
        cash_flow_cr=request.form.get("cash_flow_cr", type=float),
        eps=request.form.get("eps", type=float),
        pe_ratio=request.form.get("pe_ratio", type=float),
        roe_pct=request.form.get("roe_pct", type=float),
        roce_pct=request.form.get("roce_pct", type=float),
        dividend_pct=request.form.get("dividend_pct", type=float),
    )
    db.session.add(fs)
    db.session.commit()
    log_audit(current_user.id, "create", "FinancialStatement", fs.id, ipo_obj.company_name, fs.fiscal_year)
    flash(f"Financial statement for {fs.fiscal_year} added.", "success")
    return redirect(url_for("admin.edit_ipo", ipo_id=ipo_id))


@admin_bp.route("/ipos/<int:ipo_id>/financials/<int:financial_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_financial(ipo_id, financial_id):
    fs = FinancialStatement.query.filter_by(id=financial_id, ipo_id=ipo_id).first_or_404()
    db.session.delete(fs)
    db.session.commit()
    flash("Financial statement removed.", "info")
    return redirect(url_for("admin.edit_ipo", ipo_id=ipo_id))


# ---------------------------------------------------------------------------
# User management
# ---------------------------------------------------------------------------
@admin_bp.route("/users")
@login_required
@admin_required
def manage_users():
    query = User.query
    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(db.or_(User.full_name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%")))

    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["ADMIN_ITEMS_PER_PAGE"]
    pagination = query.order_by(User.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return render_template("admin/users.html", users=pagination.items, pagination=pagination, q=q)


@admin_bp.route("/users/<int:user_id>/toggle-role", methods=["POST"])
@login_required
@admin_required
def toggle_user_role(user_id):
    user = User.query.get_or_404(user_id)
    user.role = "user" if user.is_admin else "admin"
    db.session.commit()
    log_audit(current_user.id, "role_change", "User", user.id, user.full_name, f"New role: {user.role}")
    flash(f"{user.full_name} is now {'an admin' if user.is_admin else 'a regular user'}.", "info")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@login_required
@admin_required
def toggle_user_active(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active_account = not user.is_active_account
    db.session.commit()
    log_audit(current_user.id, "status_change", "User", user.id, user.full_name,
              "Active" if user.is_active_account else "Suspended")
    flash(f"{user.full_name}'s account is now {'active' if user.is_active_account else 'suspended'}.", "info")
    return redirect(url_for("admin.manage_users"))


def _populate_ipo_from_form(ipo_obj, form):
    """Copy validated form data onto an IPO model instance (excludes file fields, handled separately)."""
    skip_fields = {"csrf_token", "submit", "logo", "prospectus"}
    for field in form:
        if field.name in skip_fields:
            continue
        setattr(ipo_obj, field.name, field.data)

    if form.logo.data:
        rel_path = save_upload(form.logo.data, subfolder="logos")
        if rel_path:
            ipo_obj.logo_url = rel_path

    if form.prospectus.data:
        rel_path = save_upload(form.prospectus.data, subfolder="prospectus")
        if rel_path:
            ipo_obj.prospectus_url = rel_path


# ---------------------------------------------------------------------------
# News management
# ---------------------------------------------------------------------------
def _news_ipo_choices():
    return [(0, "— None —")] + [(i.id, i.company_name) for i in IPO.query.order_by(IPO.company_name.asc()).all()]


def _apply_news_categories(form):
    """Populate the category dropdown from managed Category rows, falling back
    to the form's built-in defaults if none have been configured yet."""
    managed = Category.query.filter_by(category_type="news").order_by(Category.name.asc()).all()
    if managed:
        form.category.choices = [(c.name, c.name) for c in managed]


@admin_bp.route("/news")
@login_required
@admin_required
def manage_news():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["ADMIN_ITEMS_PER_PAGE"]
    pagination = NewsArticle.query.order_by(NewsArticle.published_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template("admin/news_list.html", articles=pagination.items, pagination=pagination)


@admin_bp.route("/news/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_news():
    form = NewsForm()
    form.ipo_id.choices = _news_ipo_choices()
    _apply_news_categories(form)

    if form.validate_on_submit():
        article = NewsArticle(
            title=form.title.data.strip(), category=form.category.data,
            summary=form.summary.data.strip(), content=form.content.data,
            ipo_id=form.ipo_id.data or None, is_trending=form.is_trending.data,
        )
        article.slug = article.generate_slug()
        db.session.add(article)
        db.session.commit()
        log_audit(current_user.id, "create", "NewsArticle", article.id, article.title)
        flash("News article published.", "success")
        return redirect(url_for("admin.manage_news"))

    return render_template("admin/news_form.html", form=form, mode="add")


@admin_bp.route("/news/<int:article_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_news(article_id):
    article = NewsArticle.query.get_or_404(article_id)
    form = NewsForm(obj=article)
    form.ipo_id.choices = _news_ipo_choices()
    _apply_news_categories(form)
    if request.method == "GET":
        form.ipo_id.data = article.ipo_id or 0

    if form.validate_on_submit():
        article.title = form.title.data.strip()
        article.category = form.category.data
        article.summary = form.summary.data.strip()
        article.content = form.content.data
        article.ipo_id = form.ipo_id.data or None
        article.is_trending = form.is_trending.data
        db.session.commit()
        log_audit(current_user.id, "update", "NewsArticle", article.id, article.title)
        flash("News article updated.", "success")
        return redirect(url_for("admin.manage_news"))

    return render_template("admin/news_form.html", form=form, mode="edit", article=article)


@admin_bp.route("/news/<int:article_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_news(article_id):
    article = NewsArticle.query.get_or_404(article_id)
    title = article.title
    db.session.delete(article)
    db.session.commit()
    log_audit(current_user.id, "delete", "NewsArticle", article_id, title)
    flash("News article deleted.", "info")
    return redirect(url_for("admin.manage_news"))


# ---------------------------------------------------------------------------
# Category management (currently powers the news category pick-list)
# ---------------------------------------------------------------------------
@admin_bp.route("/categories")
@login_required
@admin_required
def manage_categories():
    categories = Category.query.order_by(Category.category_type.asc(), Category.name.asc()).all()
    return render_template("admin/categories.html", categories=categories)


@admin_bp.route("/categories/add", methods=["POST"])
@login_required
@admin_required
def add_category():
    name = request.form.get("name", "").strip()
    category_type = request.form.get("category_type", "news")
    if not name:
        flash("Category name is required.", "danger")
    elif Category.query.filter_by(name=name, category_type=category_type).first():
        flash("That category already exists.", "danger")
    else:
        cat = Category(name=name, category_type=category_type)
        db.session.add(cat)
        db.session.commit()
        log_audit(current_user.id, "create", "Category", cat.id, cat.name)
        flash(f"Category '{name}' added.", "success")
    return redirect(url_for("admin.manage_categories"))


@admin_bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_category(category_id):
    cat = Category.query.get_or_404(category_id)
    name = cat.name
    db.session.delete(cat)
    db.session.commit()
    log_audit(current_user.id, "delete", "Category", category_id, name)
    flash(f"Category '{name}' removed.", "info")
    return redirect(url_for("admin.manage_categories"))


# ---------------------------------------------------------------------------
# Audit logs
# ---------------------------------------------------------------------------
@admin_bp.route("/audit-logs")
@login_required
@admin_required
def audit_logs():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["ADMIN_ITEMS_PER_PAGE"]
    pagination = (
        AuditLog.query.options(joinedload(AuditLog.actor))
        .order_by(AuditLog.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return render_template("admin/audit_logs.html", logs=pagination.items, pagination=pagination)


# ---------------------------------------------------------------------------
# Data export hub
# ---------------------------------------------------------------------------
@admin_bp.route("/export")
@login_required
@admin_required
def export_hub():
    return render_template("admin/export.html")


def _csv_response(filename, header, rows):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(header)
    writer.writerows(rows)
    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response


@admin_bp.route("/export/users.csv")
@login_required
@admin_required
def export_users_csv():
    rows = [
        (u.id, u.full_name, u.email, u.role, u.is_active_account, u.created_at)
        for u in User.query.order_by(User.created_at.asc()).all()
    ]
    return _csv_response("users_export.csv", ["ID", "Name", "Email", "Role", "Active", "Joined"], rows)


@admin_bp.route("/export/news.csv")
@login_required
@admin_required
def export_news_csv():
    rows = [
        (a.id, a.title, a.category, a.is_trending, a.published_at)
        for a in NewsArticle.query.order_by(NewsArticle.published_at.asc()).all()
    ]
    return _csv_response("news_export.csv", ["ID", "Title", "Category", "Trending", "Published"], rows)


@admin_bp.route("/export/audit-logs.csv")
@login_required
@admin_required
def export_audit_logs_csv():
    rows = [
        (l.id, l.actor.full_name if l.actor else "—", l.action, l.target_type, l.target_label, l.created_at)
        for l in AuditLog.query.order_by(AuditLog.created_at.asc()).all()
    ]
    return _csv_response("audit_logs_export.csv", ["ID", "Actor", "Action", "Target Type", "Target", "When"], rows)
