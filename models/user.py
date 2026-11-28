from flask import current_app
import os
from datetime import datetime, UTC
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import db

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False)
    tag = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(50), unique=True, nullable=False)
    role = db.Column(db.String(20), default="user", nullable=False)
    is_banned = db.Column(db.Boolean, default=False, nullable=False)
    avatar = db.Column(db.String(255))
    banner = db.Column(db.String(255))
    bio = db.Column(db.String(150))
    city = db.Column(db.String(50))
    birthdate = db.Column(db.String(10))
    profile_track_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.now(UTC))
    reset_token = db.Column(db.String(255), nullable=True)


def register_user(username, tag, password, email):
    if get_user_by_tag(tag) or get_user_by_email(email):
        return None
    hashed_password = generate_password_hash(password)
    user = User(username=username, tag=tag, password=hashed_password, email=email)

    db.session.add(user)
    db.session.commit()

    return user


def login_user(password=None, tag=None, email=None, oauth_login=False):
    if tag:
        user = db.session.query(User).filter_by(tag=tag).first()
    elif email:
        user = db.session.query(User).filter_by(email=email).first()
    if user is None:
        return None

    if oauth_login:
        return user

    if password and check_password_hash(user.password, password):
        return user

    return None


def get_user_by_id(id):
    user = db.session.query(User).filter_by(id=id).first()
    return user


def get_user_by_tag(tag):
    user = db.session.query(User).filter_by(tag=tag).first()
    return user


def get_user_by_email(email):
    user = db.session.query(User).filter_by(email=email).first()
    return user


def update_user_avatar(user_id, file, filename):
    file.save(os.path.join(current_app.config["AVATAR_FOLDER"], filename))
    
    user = db.session.get(User, user_id)
    if user:
        user.avatar = filename
        db.session.commit()


def update_user_banner(user_id, file, filename):
    file.save(os.path.join(current_app.config["BANNER_FOLDER"], filename))
    
    user = db.session.get(User, user_id)
    if user:
        user.banner = filename
        db.session.commit()


def update_user_role(user_id, role):
    user = db.session.get(User, user_id)
    if user:
        user.role = role
        db.session.commit()


def update_password(user_id, password):
    user = db.session.get(User, user_id)
    if user:
        user.password = generate_password_hash(password)
        user.reset_token = None
        db.session.commit()