"""app/auth/routes.py — registration, login, logout, password reset, email
verification, and profile management."""

import secrets
from datetime import datetime, timedelta

from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message

from app.auth import auth_bp
from app.extensions import db, mail, limiter
from app.forms import RegisterForm, LoginForm, ForgotPasswordForm, ResetPasswordForm, ProfileForm, ChangePasswordForm
from app.models import User
from app.utils import save_upload


def _send_verification_email(user):
    """Best-effort — never blocks registration if mail isn't configured."""
    token = secrets.token_urlsafe(32)
    user.email_verification_token = token
    db.session.commit()

    try:
        verify_url = url_for("auth.verify_email", token=token, _external=True)
        msg = Message(
            "Verify your IPO Ledger email",
            recipients=[user.email],
            body=f"Welcome to IPO Ledger! Verify your email to enable reminders: {verify_url}",
        )
        mail.send(msg)
    except Exception as e:
        current_app.logger.warning(f"Verification email failed for {user.email}: {e}")


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(email=form.email.data.lower()).first()
        if existing:
            flash("An account with this email already exists. Please log in instead.", "warning")
            return render_template("auth/register.html", form=form)

        user = User(full_name=form.full_name.data.strip(), email=form.email.data.lower().strip())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        _send_verification_email(user)

        flash("Account created successfully. We've sent a verification link to your email — please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user and user.check_password(form.password.data):
            if not user.is_active_account:
                flash("This account has been suspended. Contact support for help.", "danger")
                return render_template("auth/login.html", form=form)

            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get("next")
            flash(f"Welcome back, {user.full_name}!", "success")
            return redirect(next_page or url_for("dashboard.index"))
        if not user:
            flash("No account found with this email. Please sign up first.", "warning")
        else:
            flash("Incorrect password. Please try again.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))


@auth_bp.route("/verify-email/<token>")
def verify_email(token):
    user = User.query.filter_by(email_verification_token=token).first()
    if not user:
        flash("That verification link is invalid or has already been used.", "danger")
        return redirect(url_for("main.home"))

    user.email_verified = True
    user.email_verification_token = None
    db.session.commit()
    flash("Your email has been verified. Thanks!", "success")
    return redirect(url_for("main.home") if not current_user.is_authenticated else url_for("dashboard.index"))


@auth_bp.route("/resend-verification", methods=["POST"])
@login_required
@limiter.limit("3 per hour")
def resend_verification():
    if current_user.email_verified:
        flash("Your email is already verified.", "info")
    else:
        _send_verification_email(current_user)
        flash("Verification email sent — please check your inbox.", "success")
    return redirect(request.referrer or url_for("dashboard.index"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("5 per hour")
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user:
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            user.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
            db.session.commit()

            reset_url = url_for("auth.reset_password", token=token, _external=True)
            try:
                msg = Message("Reset Your Password - IPO Tracker",
                               recipients=[user.email],
                               body=f"Click here to reset your password: {reset_url}\nThis link expires in 1 hour.")
                mail.send(msg)
            except Exception as e:
                current_app.logger.warning(f"Mail send failed: {e}")

        # Always show a generic message to avoid leaking whether an email exists
        flash("If that email exists, a password reset link has been sent.", "info")
        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html", form=form)


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.reset_token_expiry or user.reset_token_expiry < datetime.utcnow():
        flash("That reset link is invalid or has expired.", "danger")
        return redirect(url_for("auth.forgot_password"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.reset_token = None
        user.reset_token_expiry = None
        db.session.commit()
        flash("Your password has been reset. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", form=form, token=token)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    password_form = ChangePasswordForm()

    if form.validate_on_submit():
        if form.email.data.lower() != current_user.email:
            if User.query.filter_by(email=form.email.data.lower()).first():
                flash("That email is already in use.", "danger")
                return render_template("auth/profile.html", form=form, password_form=password_form)
            # Changing email invalidates verification — require re-verification
            current_user.email_verified = False

        current_user.full_name = form.full_name.data.strip()
        current_user.email = form.email.data.lower().strip()
        current_user.notify_email = form.notify_email.data
        current_user.theme_preference = form.theme_preference.data

        if form.avatar.data:
            rel_path = save_upload(form.avatar.data, subfolder="avatars")
            if rel_path:
                current_user.avatar_url = rel_path

        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", form=form, password_form=password_form)


@auth_bp.route("/profile/change-password", methods=["POST"])
@login_required
@limiter.limit("5 per hour")
def change_password():
    password_form = ChangePasswordForm()
    form = ProfileForm(obj=current_user)  # re-instantiate so the page can re-render on error

    if password_form.validate_on_submit():
        if not current_user.check_password(password_form.current_password.data):
            flash("Current password is incorrect.", "danger")
        else:
            current_user.set_password(password_form.new_password.data)
            db.session.commit()
            flash("Password changed successfully.", "success")
            return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", form=form, password_form=password_form)
