from flask import Flask, Blueprint, current_app, render_template, request, redirect, url_for, session, abort
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from extensions import google
from services.mail_service import send_reset_email
from models.user import register_user, login_user, get_user_by_tag, get_user_by_email, update_password
from models.ban import is_banned
from utils.validators import is_valid_tag, is_valid_username, is_valid_password, is_valid_email
from utils.helpers import generate_unique_tag

auth_bp = Blueprint('auth', __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        tag = request.form.get("tag", "").strip().lower()
        password = request.form.get("password", "").strip()
        email = request.form.get("email", "").strip()

        def render_register(**kwargs):
            return render_template(
                "auth/register.html",
                username=username,
                tag=tag,
                email=email,
                **kwargs,
            )

        if not tag and username and password and email:
            tag = generate_unique_tag(username)
            return render_template("auth/register.html",
                                   info="Tag generated automatically. Confirm to register",
                                   username=username, tag=tag, email=email)

        validations = [
            (not username or not password, "Username and password are required"),
            (not is_valid_username(username), "Username must be 2-20 characters"),
            (not is_valid_password(password), "Password must be 6-128 characters with uppercase and digit"),
            (not is_valid_tag(tag), "Tag must be 3-20 chars, only a-z, 0-9, _"),
            (get_user_by_tag(tag) is not None, "Tag already taken"),
            (not email, "Email is required"),
            (not is_valid_email(email), "Invalid email"),
            (get_user_by_email(email) is not None, "A user with this email already exists"),
        ]

        for is_invalid, error_message in validations:
            if is_invalid:
                return render_register(error=error_message)
        
        user = register_user(username=username, tag=tag, password=password, email=email)
        
        if user:
            session["user_id"] = user.id
            session["tag"] = user.tag
            session["email"] = user.email
            session["role"] = user.role
            session["avatar"] = user.avatar

            return redirect(url_for("posts.feed"))
    
    return render_template("auth/register.html", error=None)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_input = request.form.get("login_input", "").strip()
        password = request.form.get("password", "").strip()

        user = None

        if is_valid_tag(login_input):
            user = login_user(tag=login_input, password=password)

        elif is_valid_email(login_input):
            user = login_user(email=login_input, password=password)

        if not user:
            return render_template("auth/login.html", error="Incorrect login or password", login_input=login_input)

        elif is_banned(user.id):
            return render_template("auth/login.html", error="User is banned", login_input=login_input)

        session["user_id"] = user.id
        session["tag"] = user.tag
        session["email"] = user.email
        session["role"] = user.role
        session["avatar"] = user.avatar

        return redirect(url_for("posts.feed"))

    return render_template("auth/login.html", error=None)


@auth_bp.route("/login/google")
def google_login():
    redirect_url = url_for('auth.callback', _external=True)
    return google.authorize_redirect(redirect_url)


@auth_bp.route("/callback")
def callback():
    token = google.authorize_access_token()
    userinfo = token.get("userinfo")

    if not userinfo:
        abort(400)

    email = userinfo.get("email")
    email_verified = userinfo.get("email_verified")

    if not email_verified:
        return render_template("auth/register.html", error="Your Google email address is not verified")

    user = login_user(email=email, oauth_login=True)

    if not user:
        return render_template("auth/register.html", error="No user found with this email address", email=email)
    elif is_banned(user.id):
        return render_template("auth/login.html", error="User is banned", tag=user.tag, email=email)

    session["user_id"] = user.id
    session["tag"] = user.tag
    session["email"] = user.email
    session["role"] = user.role
    session["avatar"] = user.avatar

    return redirect(url_for("posts.feed"))


@auth_bp.route("/forgot_password", methods=["GET","POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user = get_user_by_email(email)

        if user:
            send_reset_email(user.email)

        return render_template("auth/forgot_password.html",
                                email=email,
                                info="A link has been sent to the email address, if it exists"
        )

    return render_template("auth/forgot_password.html")


@auth_bp.route("/reset_password/<token>", methods=["GET","POST"])
def reset_password(token):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])

    try:
        email = s.loads(token, salt='password-reset', max_age=3600)

    except (SignatureExpired, BadSignature): # Токен устарел или поврежден/подделан
        return render_template("auth/reset_password.html",
            error="The link has expired. Request a new one?"
        )

    user = get_user_by_email(email)

    if not user or user.reset_token != token:
        return render_template("auth/reset_password.html",
            error="This link is invalid or has already been replaced"
        )

    if request.method == "POST":
        password = request.form.get("password", "")
        password_confirm = request.form.get("password_confirm", "")
        user = get_user_by_email(email)

        if not is_valid_password(password):
            return render_template("auth/reset_password.html",
                error="Password must be 6-128 characters with uppercase and digit"
            )

        if password != password_confirm:
            return render_template("auth/reset_password.html",
                error="Passwords do not match"
            )
        
        update_password(user.id, password)

        session["user_id"] = user.id
        session["tag"] = user.tag
        session["email"] = user.email
        session["role"] = user.role
        session["avatar"] = user.avatar

        return redirect(url_for("posts.feed"))

    return render_template("auth/reset_password.html", token=token)

