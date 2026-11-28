import pytest
import os
import tempfile
from app import create_app
from database.db import db
from unittest.mock import patch

from models import *

@pytest.fixture
def app():
    app = create_app()
    app.config.update({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
    })
    
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    
    with app.app_context():
        db.create_all()
    
    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()
    
    os.close(db_fd)
    os.unlink(db_path)


# Clients

@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_client(app):
    client = app.test_client()
    client.post("/register", data={
        "username": "username",
        "tag": "user_tag",
        "password": "Password1",
        "email": "username@gmail.com"
    })
    client.post("/login", data={
        "login_input": "user_tag",
        "password": "Password1",
    })
    return client


@pytest.fixture
def auth_foreign_client(app):
    client = app.test_client()

    client.post("/register", data={
        "username": "username",
        "tag": "user_tag2",
        "password": "Password1",
        "email": "username1@gmail.com"
    })

    client.post("/login", data={
        "login_input": "user_tag2",
        "password": "Password1",
    })
    
    return client


@pytest.fixture
def auth_mod_client(app):
    client = app.test_client()

    client.post("/register", data={
        "username": "moder_username",
        "tag": "moder_tag",
        "password": "Password1",
        "email": "moderator@gmail.com"
    })

    client.post("/login", data={
        "login_input": "moder_tag",
        "password": "Password1",
    })
    
    with app.app_context():
        user = db.session.query(User).filter_by(tag="moder_tag").first()
        user.role = "moderator"

        db.session.commit()

    client.get("/logout")
    client.post("/login", data={"login_input": "moder_tag", "password": "Password1"})

    return client


@pytest.fixture
def auth_admin_client(app):
    client = app.test_client()

    client.post("/register", data={
        "username": "admin_username",
        "tag": "admin_tag",
        "password": "Password1",
        "email": "admin1@gmail.com"
    })

    client.post("/login", data={
        "login_input": "admin_tag",
        "password": "Password1",
    })
    
    with app.app_context():
        user = db.session.query(User).filter_by(tag="admin_tag").first()
        user.role = "admin"

        db.session.commit()

    client.get("/logout")
    client.post("/login", data={"login_input": "admin_tag", "password": "Password1"})
    
    return client


@pytest.fixture
def google_callback(client):
    def _callback(email="username@gmail.com", email_verified=True):
        fake_token = {
            "userinfo": {
                "email": email,
                "email_verified": email_verified
            }
        }
        with patch("routes.auth.google.authorize_access_token", return_value=fake_token):
            return client.get("/callback")
            
    return _callback



# Posts

@pytest.fixture
def create_post():
    def _create(client, content="post content", is_public=1):
        return client.post("/post/create", data={
            "content": content,
            "is_public": is_public,
        })
    return _create


@pytest.fixture
def create_public_post():
    def _create(client, content="post content", tag="public_tag"):
        return client.post(f"/public/{tag}/post/create", data={
            "content": content
        })
    return _create


# Comments

@pytest.fixture
def create_comment(create_post):
    def _create(client, content="comment content", is_public=1):
        create_post(client, is_public=is_public)

        return client.post("/post/1/comment/create", data={
            "content": content,
        })
    
    return _create


# Replies

@pytest.fixture
def create_reply(create_comment):
    def _create(client, content="reply content", is_public=1):
        create_comment(client, is_public=is_public)

        return client.post("/post/1/comment/1/reply/create", data={
            "content": content,
        })
    
    return _create


# Follows

@pytest.fixture
def follow_user():
    def _follow(client, following_id=2):
        return client.post(f"/follow/{following_id}")
    return _follow


@pytest.fixture
def follow_public():
    def _follow(client, public_id=1):
        return client.post(f"/publics/follow/{public_id}")
    return _follow


# Publics

@pytest.fixture
def create_public():
    def _create(client, name="public name", tag="public_tag", bio=None, avatar=None, banner=None):
        return client.post("/publics/create", data={
            "name": name,
            "tag": tag,
            "bio": bio,
            "avatar": avatar,
            "banner": banner
        }, content_type="multipart/form-data")
    return _create


@pytest.fixture
def get_member():
    def _get(client, public_id=1):
        with app.app_context():
            user_id = session.get("user_id")
            member = db.session.query(PublicMember).filter_by(
                user_id=user_id,
                public_id=public_id
            ).first()
        return member
    return _get


@pytest.fixture
def kick_member():
    def _kick(client, tag="public_tag", member_id=2):
        return client.post(f"/publics/{tag}/members/{member_id}/kick")
    return _kick


@pytest.fixture
def change_member_role():
    def _change(client, member_id, new_role):
        return client.post(
            f"/publics/public_tag/members/{member_id}/role",
            data={"new_role": new_role}
        )
    return _change


# Blocks

@pytest.fixture
def block_user():
    def _block(client, profile_user_id=2):
        return client.post(
            f"/toggle_block/user/{profile_user_id}"
        )
    return _block


@pytest.fixture
def block_public():
    def _block(client, public_tag="public_tag"):
        return client.post(
            f"/toggle_block/publics/{public_tag}"
        )
    return _block


@pytest.fixture
def public_block_user():
    def _block(client, public_tag="public_tag", profile_user_id=1):
        return client.post(
            f"/toggle_block/publics/{public_tag}/user/{profile_user_id}"
        )
    return _block


# Ban

@pytest.fixture
def ban():
    def _ban(client, profile_user_id=2, reason="reason"):
        return client.post(
            f"/ban/{profile_user_id}",
            data={"ban_reason": reason}
        )
    return _ban


@pytest.fixture
def unban():
    def _unban(client, ban_id=1):
        return client.post(f"/unban/{ban_id}")
    return _unban


# Mute

@pytest.fixture
def mute():
    def _mute(client, profile_user_id=2, reason="reason", duration="24h"):
        return client.post(
            f"/mute/{profile_user_id}",
            data={
                "mute_reason": reason,
                "mute_duration": duration
            }
        )
    return _mute


@pytest.fixture
def unmute():
    def _unmute(client, mute_id=1):
        return client.post(f"/unmute/{mute_id}")
    return _unmute


# Report

@pytest.fixture
def report():
    def _report(client, source_type="user", source_id=2, reason="reason", redirect_to="profile"):
        return client.post(
            f"/report/{source_type}/{source_id}",
            data={
                "redirect_to": redirect_to,
                "report_reason": reason
            }
        )
    return _report

@pytest.fixture
def resolve_report():
    def _resolve_report(client, report_id=1):
        return client.post(f"/resolve_report/{report_id}")
    return _resolve_report