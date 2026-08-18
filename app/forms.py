"""app/forms.py — Flask-WTF forms for auth, IPO CRUD, and search."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (
    StringField, PasswordField, BooleanField, TextAreaField, SelectField,
    DecimalField, IntegerField, DateField, SubmitField
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, NumberRange


class RegisterForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password", validators=[DataRequired(), EqualTo("password", message="Passwords must match")]
    )
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember_me = BooleanField("Remember Me")
    submit = SubmitField("Log In")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    submit = SubmitField("Send Reset Link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password", validators=[DataRequired(), EqualTo("password", message="Passwords must match")]
    )
    submit = SubmitField("Reset Password")


class ProfileForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    avatar = FileField("Avatar", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp"])])
    notify_email = BooleanField("Email me about my watchlist (opening/closing/listing reminders)")
    theme_preference = SelectField("Theme Preference", choices=[("light", "Light"), ("dark", "Dark")])
    submit = SubmitField("Save Changes")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current Password", validators=[DataRequired()])
    new_password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm New Password", validators=[DataRequired(), EqualTo("new_password", message="Passwords must match")]
    )
    submit = SubmitField("Change Password")


class IPOForm(FlaskForm):
    company_name = StringField("Company Name", validators=[DataRequired(), Length(max=150)])
    logo = FileField("Company Logo", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp"])])
    sector = StringField("Sector", validators=[DataRequired(), Length(max=80)])
    exchange = SelectField("Exchange", choices=[("NSE", "NSE"), ("BSE", "BSE"), ("NSE,BSE", "NSE & BSE")])
    ipo_type = SelectField("IPO Type", choices=[("Mainboard", "Mainboard"), ("SME", "SME")])

    issue_open_date = DateField("Issue Open Date", validators=[Optional()])
    issue_close_date = DateField("Issue Close Date", validators=[Optional()])
    listing_date = DateField("Listing Date", validators=[Optional()])

    price_band_low = DecimalField("Price Band (Low)", validators=[Optional()], places=2)
    price_band_high = DecimalField("Price Band (High)", validators=[Optional()], places=2)
    issue_price = DecimalField("Issue Price", validators=[Optional()], places=2)
    face_value = DecimalField("Face Value", validators=[Optional()], places=2)
    lot_size = IntegerField("Lot Size", validators=[Optional(), NumberRange(min=1)])
    min_investment = DecimalField("Minimum Investment", validators=[Optional()], places=2)
    max_investment = DecimalField("Maximum Investment", validators=[Optional()], places=2)

    issue_size_cr = DecimalField("Issue Size (₹ Cr)", validators=[Optional()], places=2)
    fresh_issue_cr = DecimalField("Fresh Issue (₹ Cr)", validators=[Optional()], places=2)
    offer_for_sale_cr = DecimalField("Offer For Sale (₹ Cr)", validators=[Optional()], places=2)

    retail_quota_pct = DecimalField("Retail Quota %", validators=[Optional()], places=2)
    qib_quota_pct = DecimalField("QIB Quota %", validators=[Optional()], places=2)
    nii_quota_pct = DecimalField("NII Quota %", validators=[Optional()], places=2)

    registrar = StringField("Registrar", validators=[Optional(), Length(max=150)])
    lead_manager = StringField("Lead Manager(s)", validators=[Optional(), Length(max=200)])

    description = TextAreaField("Company Description", validators=[Optional()])
    pros = TextAreaField("Pros (one per line)", validators=[Optional()])
    cons = TextAreaField("Cons (one per line)", validators=[Optional()])
    objects_of_issue = TextAreaField("Objects of Issue (one per line)", validators=[Optional()])

    status = SelectField(
        "Status",
        choices=[("upcoming", "Upcoming"), ("open", "Open"), ("closed", "Closed"), ("listed", "Listed")],
    )
    gmp = DecimalField("GMP (₹)", validators=[Optional()], places=2)
    expected_listing_price = DecimalField("Expected Listing Price", validators=[Optional()], places=2)
    listing_gain_pct = DecimalField("Listing Gain %", validators=[Optional()], places=2)
    current_market_price = DecimalField("Current Market Price", validators=[Optional()], places=2)

    prospectus = FileField("Prospectus (PDF)", validators=[Optional(), FileAllowed(["pdf"])])

    submit = SubmitField("Save IPO")


class SearchForm(FlaskForm):
    q = StringField("Search", validators=[Optional()])
    sector = SelectField("Sector", validators=[Optional()], choices=[])
    exchange = SelectField(
        "Exchange", validators=[Optional()],
        choices=[("", "All Exchanges"), ("NSE", "NSE"), ("BSE", "BSE")]
    )
    status = SelectField(
        "Status", validators=[Optional()],
        choices=[("", "All Status"), ("upcoming", "Upcoming"), ("open", "Open"),
                 ("closed", "Closed"), ("listed", "Listed")]
    )
    submit = SubmitField("Search")


class ReviewForm(FlaskForm):
    rating = SelectField("Rating", choices=[(str(i), f"{i} Star{'s' if i > 1 else ''}") for i in range(5, 0, -1)])
    comment = TextAreaField("Comment", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Submit Review")


class NewsForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    category = SelectField(
        "Category",
        choices=[
            ("General", "General"), ("Market Update", "Market Update"), ("Listing", "Listing"),
            ("GMP", "GMP"), ("Regulatory", "Regulatory"), ("Subscription", "Subscription"),
        ],
    )
    summary = StringField("Summary", validators=[DataRequired(), Length(max=300)])
    content = TextAreaField("Content", validators=[Optional()])
    ipo_id = SelectField("Related IPO (optional)", validators=[Optional()], coerce=int, choices=[])
    is_trending = BooleanField("Mark as Trending")
    submit = SubmitField("Save Article")
