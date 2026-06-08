"""
routes/notifications.py – Notification retrieval for logged-in users.

Endpoints:
  GET   /notifications          – list own notifications
  PUT   /notifications/<id>/read – mark single notification as read
  PUT   /notifications/read-all  – mark all as read
"""
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from extensions import db
from models import Notification
from utils.helpers import ok, not_found, forbidden, current_user

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notifications_bp.get("")
@jwt_required()
def list_notifications():
    user     = current_user()
    unread_only = request.args.get("unread", "false").lower() == "true"
    page     = max(1, request.args.get("page",     1,  type=int))
    per_page = min(50, request.args.get("per_page", 20, type=int))

    query = Notification.query.filter_by(user_id=user.id)
    if unread_only:
        query = query.filter_by(is_read=False)
    query = query.order_by(Notification.created_at.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()

    return ok({
        "items":        [n.to_dict() for n in pagination.items],
        "total":        pagination.total,
        "unread_count": unread_count,
        "page":         pagination.page,
        "total_pages":  pagination.pages,
    })


@notifications_bp.put("/<int:notif_id>/read")
@jwt_required()
def mark_read(notif_id):
    user   = current_user()
    notif  = Notification.query.get(notif_id)
    if not notif:
        return not_found("Notification")
    if notif.user_id != user.id:
        return forbidden()

    notif.is_read = True
    db.session.commit()
    return ok(message="Marked as read.")


@notifications_bp.put("/read-all")
@jwt_required()
def mark_all_read():
    user = current_user()
    Notification.query.filter_by(user_id=user.id, is_read=False)\
        .update({"is_read": True})
    db.session.commit()
    return ok(message="All notifications marked as read.")
