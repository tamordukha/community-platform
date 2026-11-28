from flask import Flask, session, redirect, url_for
from flask_wtf.csrf import CSRFProtect
from flask_apscheduler import APScheduler
from config import Config
from database.db import db, init_db
from extensions import mail, oauth

from models.mute import expire_mutes
from models import *

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    init_db(app)
    mail.init_app(app)
    oauth.init_app(app)

    CSRFProtect(app)
    register_routes(app)
    
    return app

def register_routes(app):
    from routes.auth import auth_bp
    from routes.posts import posts_bp
    from routes.comments import comments_bp
    from routes.replies import replies_bp
    from routes.likes import likes_bp
    from routes.profiles import profiles_bp
    from routes.api import api_bp
    from routes.follows import follows_bp
    from routes.publics import publics_bp
    from routes.reposts import reposts_bp
    from routes.blocks import blocks_bp
    from routes.bans import bans_bp
    from routes.mutes import mutes_bp
    from routes.reports import reports_bp
    from routes.moderation import moderation_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(posts_bp)
    app.register_blueprint(comments_bp)
    app.register_blueprint(replies_bp)
    app.register_blueprint(likes_bp)
    app.register_blueprint(profiles_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(follows_bp)
    app.register_blueprint(publics_bp)
    app.register_blueprint(reposts_bp)
    app.register_blueprint(blocks_bp)
    app.register_blueprint(bans_bp)
    app.register_blueprint(mutes_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(moderation_bp)

app = create_app()


@app.before_request
def check_banned_user():
    user_id = session.get("user_id")
    if user_id:
        user = get_user_by_id(user_id)
        if user and user.is_banned:
            session.clear()
            return redirect(url_for("auth.login"))


scheduler = APScheduler()
scheduler.init_app(app)
scheduler.start()

@scheduler.task('interval', id='expire_mutes_job', hours=1)
def scheduled_expire_mutes():
    with scheduler.app.app_context():
        expire_mutes()


if __name__ == "__main__":
    app.run()