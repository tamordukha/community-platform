from flask import current_app
from datetime import datetime, UTC
from database.db import db

class PostView(db.Model):
    __tablename__ = "post_views"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    post_id = db.Column(db.Integer, nullable=False)
    view_count = db.Column(db.Integer, nullable=False)
    last_viewed_at = db.Column(
        db.DateTime, 
        default=lambda: datetime.now(UTC), 
        onupdate=lambda: datetime.now(UTC)
    )

    __table_args__ = (db.UniqueConstraint('user_id', 'post_id', name='unique_post_view'),)


def get_post_view(user_id, post_id):
    view = db.session.query(PostView).filter_by(user_id=user_id, post_id=post_id).first()
    return view

def get_post_view_count(user_id, post_id):
    count = db.session.query(PostView).filter_by(user_id=user_id, post_id=post_id).count()
    return count


def increment_post_view(user_id, post_id):
    view = db.session.query(PostView).filter_by(user_id=user_id, post_id=post_id).first()
    
    if view:
        view.view_count += 1
    else:
        view = PostView(user_id=user_id, post_id=post_id)
        db.session.add(view)
        
    db.session.commit()