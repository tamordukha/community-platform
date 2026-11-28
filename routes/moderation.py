from flask import Flask, Blueprint, current_app, render_template, request, redirect, url_for, session, abort, flash, jsonify
from models.ban import get_filter_bans
from models.report import get_filter_reports, prepare_reports
from models.mute import get_filter_mutes
from models.user import get_user_by_id

from utils.permissions import is_moderator

moderation_bp = Blueprint("moderation", __name__)

@moderation_bp.route("/moderation")
def moderation_page():
    if not session.get("user_id"):
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"error": "Unauthorized"}), 401
        return redirect(url_for("auth.login"))

    current_user = get_user_by_id(session["user_id"])

    if not is_moderator(current_user):
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"error": "You cant open moderation page"}), 403
        abort(403)

    tab = request.args.get("tab", "reports")

    if tab not in ("reports", "bans", "mutes"):
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"error": "Invalid tab"}), 400
        abort(400)

    offset = request.args.get("offset", 0, type=int)
    limit = offset+50

    if tab == "reports":
        reports = get_filter_reports(limit=limit)
        data = prepare_reports(reports) # Добавляет target
    elif tab == "bans":
        data = get_filter_bans(limit=limit)
    else:
        data = get_filter_mutes(limit=limit)

    context = {
        "tab": tab,
        "data": data,
        "offset": offset + 50,
        "has_more": len(data) == limit,
    }

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return render_template(f"moderation/_{tab}.html", **context)

    return render_template("moderation/index.html", **context)