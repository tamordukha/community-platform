from flask import url_for, current_app
from extensions import mail
from flask_mail import Message
from itsdangerous import URLSafeTimedSerializer
from database.db import db
from models.user import get_user_by_email

def send_reset_email(email):
    user = get_user_by_email(email)

    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    token = s.dumps(user.email, salt='password-reset')

    user.reset_token = token
    db.session.commit()

    msg = Message('Password reset', recipients=[user.email])
    msg.body = f'Follow the link: {url_for("auth.reset_password", token=token, _external=True)}'
    mail.send(msg)