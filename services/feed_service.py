from datetime import datetime, UTC
from models.post_view import get_post_view_count, get_post_view

def calculate_post_score(user, post):
    likes = post.likes.count()
    comments = post.comments.count()
    time_diff = datetime.now(UTC) - post.created_at
    age_hours = int(time_diff.total_seconds() / 3600)

    base_points = (likes * 2) + (comments * 3) + 3

    view = get_post_view(user.id, post.id)
    if view:
        view_count = view.count
        last_viewed_time_diff = datetime.now(UTC) - view.last_viewed_at
        last_viewed_days = int(last_viewed_time_diff.total_seconds() / 86400)
        effective_views = view_count / (1 + (last_viewed_days / 7))

        view_points = (effective_views + 1) ** 2

    score = (base_points / ((age_hours + 2) ** 1.5)) / view_points 

    return score