from app import app
from database.db import db

from unittest.mock import patch
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from time import time

from models import *

'''
auth tests:

- test_register_success
- test_register_duplicate_tag
- test_register_duplicate_email
- test_register_invalid_username
- test_register_empty_tag_generates_auto
- test_register_invalid_tag
- test_register_invalid_email
- test_register_invalid_password
- test_register_missing_fields

- test_login_success
- test_login_wrong_password
- test_login_nonexistent_tag
- test_login_nonexistent_email
- test_login_banned_user

- test_oauth_login_success
- test_oauth_login_missing_userinfo
- test_oauth_login_non_verified_email
- test_oauth_login_missing_user
- test_oauth_login_banned_user

- test_forgot_password_success

- test_reset_password_success
- test_reset_password_invalid_token
- test_reset_password_aged_token
- test_reset_password_used_token
- test_reset_password_with_invalid_new_password
- test_reset_password_mismatch
'''

# === REGISTER ==============================================

def test_register_success(client):
    response = client.post("/register", data={
        "username": "username",
        "tag": "user_tag",
        "password": "Password1",
        "email": "username@gmail.com"
    })

    assert response.status_code == 302
    assert response.headers.get("Location") == "/"


def test_register_duplicate_tag(client):
    client.post("/register", data={
        "username": "username",
        "tag": "user_tag",
        "password": "Password1",
        "email": "username@gmail.com"
    })

    response = client.post("/register", data={
        "username": "username",
        "tag": "user_tag",
        "password": "Password1",
        "email": "username1@gmail.com"
    })

    assert response.status_code == 200
    assert b"Tag already taken" in response.data


def test_register_duplicate_email(client):
    client.post("/register", data={
        "username": "username",
        "tag": "user_tag",
        "password": "Password1",
        "email": "username@gmail.com"
    })

    response = client.post("/register", data={
        "username": "username",
        "tag": "user_tag1",
        "password": "Password1",
        "email": "username@gmail.com"
    })

    assert response.status_code == 200
    assert b"A user with this email already exists" in response.data


def test_register_invalid_username(client):
    response = client.post("/register", data={
        "username": "a",
        "tag": "user_tag",
        "password": "Password1",
        "email": "username@gmail.com"
    })

    assert response.status_code == 200
    assert b"Username must be 2-20 characters" in response.data


def test_register_empty_tag_generates_auto(client):
    response = client.post("/register", data={
        "username": "username",
        "tag": "",
        "password": "Password1",
        "email": "username@gmail.com"
    })

    assert response.status_code == 200
    assert b"Tag generated automatically. Confirm to register" in response.data


def test_register_invalid_tag(client):
    response = client.post("/register", data={
        "username": "username",
        "tag": "1_invalid_tag?",
        "password": "Password1",
        "email": "username@gmail.com"
    })

    assert response.status_code == 200
    assert b"Tag must be 3-20 chars, only a-z, 0-9, _" in response.data


def test_register_invalid_email(client):
    response = client.post("/register", data={
        "username": "username",
        "tag": "user_tag",
        "password": "Password1",
        "email": ".._.@gmail.com"
    })

    assert response.status_code == 200
    assert b"Invalid email" in response.data


def test_register_invalid_password(client):
    response = client.post("/register", data={
        "username": "username",
        "tag": "user_tag",
        "password": "invalid_password",
        "email": "username@gmail.com"
    })

    assert response.status_code == 200
    assert b"Password must be 6-128 characters with uppercase and digit" in response.data


def test_register_missing_fields(client):
    response = client.post("/register", data={
        "username": "",
        "tag": "",
        "password": "",
        "email": ""
    })

    assert response.status_code == 200
    assert b"Username and password are required" in response.data


# === LOGIN ==============================================

def test_login_success(auth_client):
    auth_client.get("/logout")

    response = auth_client.post("/login", data={
        "login_input": "user_tag",
        "password": "Password1",
    })

    location = response.headers.get("Location")
    print("Redirect to:", location)

    assert response.status_code == 302
    assert location == "/"


def test_login_wrong_password(auth_client):
    auth_client.get("/logout")

    response = auth_client.post("/login", data={
        "login_input": "user_tag",
        "password": "Wrong_Password1",
    })

    assert response.status_code == 200
    assert b"Incorrect login or password" in response.data


def test_login_nonexistent_tag(auth_client):
    auth_client.get("/logout")

    response = auth_client.post("/login", data={
        "tag": "wrong_user_tag",
        "password": "Password1",
    })

    assert response.status_code == 200
    assert b"Incorrect login or password" in response.data


def test_login_nonexistent_email(auth_client):
    auth_client.get("/logout")

    response = auth_client.post("/login", data={
        "login_input": "wrong.email@gmail.com",
        "password": "Password1",
    })

    assert response.status_code == 200
    assert b"Incorrect login or password" in response.data


def test_login_banned_user(auth_client, auth_mod_client, ban):
    auth_client.get("/logout")

    ban(auth_mod_client, 1)

    response = auth_client.post("/login", data={
        "login_input": "user_tag",
        "password": "Password1",
    })

    assert response.status_code == 200
    assert b"User is banned" in response.data


# === OAUTH LOGIN ==============================================

def test_oauth_login_success(auth_client, google_callback):
    auth_client.get("logout")

    response = google_callback()

    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    with auth_client.session_transaction() as sess:
        assert "user_id" in sess


def test_oauth_login_missing_userinfo(auth_client):
    auth_client.get("logout")

    with patch("routes.auth.google.authorize_access_token", return_value={}):
        response = auth_client.get("/callback")

    assert response.status_code == 400


def test_oauth_login_non_verified_email(auth_client, google_callback):
    auth_client.get("logout")

    response = google_callback(email_verified=False)

    assert response.status_code == 200
    assert b"Your Google email address is not verified" in response.data


def test_oauth_login_missing_user(google_callback):
    response = google_callback()

    assert response.status_code == 200
    assert b"No user found with this email address" in response.data


def test_oauth_login_banned_user(auth_client, auth_mod_client, ban, google_callback):
    ban(auth_mod_client, 1)
    auth_client.get("logout")

    response = google_callback()

    assert response.status_code == 200
    assert b"User is banned" in response.data


# === FORGOT/RESET PASSWORD ==============================================

def test_forgot_password_success(auth_client):
    auth_client.get("logout")

    with patch("routes.auth.send_reset_email") as mock_send_email:
        response = auth_client.post(
            "/forgot_password",
            data={"email": "username@gmail.com"}
        )

    assert response.status_code == 200
    assert b"A link has been sent to the email address, if it exists" in response.data


def test_reset_password_success(auth_client):
    auth_client.get("logout")

    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    valid_token = s.dumps("username@gmail.com", salt="password-reset")

    with app.app_context():
        user = User.query.filter_by(email="username@gmail.com").first()
        user.reset_token = valid_token
        db.session.commit()

    response = auth_client.post(
        f"/reset_password/{valid_token}",
        data={
            "password": "NewPassword1",
            "password_confirm": "NewPassword1"
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_reset_password_invalid_token(auth_client):
    auth_client.get("logout")

    response = auth_client.get("/reset_password/invalid_token")

    assert response.status_code == 200
    assert b"The link has expired. Request a new one?" in response.data


def test_reset_password_aged_token(auth_client):
    auth_client.get("logout")

    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    past_time = time() - 3601

    with patch("time.time", return_value=past_time):
        expired_token = s.dumps("username@gmail.com", salt="password-reset")

    response = auth_client.get(f"/reset_password/{expired_token}")

    assert response.status_code == 200
    assert b"The link has expired. Request a new one?" in response.data


def test_reset_password_used_token(auth_client):
    auth_client.get("logout")

    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    used_token = s.dumps("username@gmail.com", salt="password-reset")

    auth_client.post(
        f"/reset_password/{used_token}",
        data={
            "password": "NewPassword1",
            "password_confirm": "NewPassword1"
        }
    )

    response = auth_client.get(f"/reset_password/{used_token}")

    assert response.status_code == 200
    assert b"This link is invalid or has already been replaced" in response.data


def test_reset_password_with_invalid_new_password(auth_client):
    auth_client.get("logout")

    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    valid_token = s.dumps("username@gmail.com", salt="password-reset")

    with app.app_context():
        user = User.query.filter_by(email="username@gmail.com").first()
        user.reset_token = valid_token
        db.session.commit()

    response = auth_client.post(
        f"/reset_password/{valid_token}",
        data={
            "password": "invalid_password",
            "password_confirm": "invalid_password"
        }
    )

    assert response.status_code == 200
    assert b"Password must be 6-128 characters with uppercase and digit" in response.data


def test_reset_password_mismatch(auth_client):
    auth_client.get("logout")

    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    valid_token = s.dumps("username@gmail.com", salt="password-reset")

    with app.app_context():
        user = User.query.filter_by(email="username@gmail.com").first()
        user.reset_token = valid_token
        db.session.commit()

    response = auth_client.post(
        f"/reset_password/{valid_token}",
        data={
            "password": "NewPassword1",
            "password_confirm": "MismatchPassword1"
        }
    )

    assert response.status_code == 200
    assert b"Passwords do not match" in response.data