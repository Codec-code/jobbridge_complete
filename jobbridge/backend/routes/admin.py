"""
routes/admin.py – Admin-only management and dashboard statistics.

Endpoints:
  GET   /admin/stats               – platform overview metrics
  GET   /admin/users               – list all users
  PUT   /admin/users/<id>/toggle   – activate / deactivate account
  GET   /admin/notifications/<uid> – view any user's notifications
"""
from flask import Blueprint, request
from extensions import db
from models import (User, EmployerProfile, EmployeeProfile,
                    Job, Application, VerificationRequest, Notification)
from utils.helpers import ok, error, not_found, paginate, role_required, current_user

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ── Platform stats ────────────────────────────────────────────────────────────

@admin_bp.get("/stats")
@role_required("admin")
def stats():
    total_users       = User.query.count()
    total_employers   = User.query.filter_by(role="employer").count()
    total_employees   = User.query.filter_by(role="employee").count()
    verified_employers= EmployerProfile.query.filter_by(verification_status="verified").count()
    verified_employees= EmployeeProfile.query.filter_by(verification_status="verified").count()
    total_jobs        = Job.query.count()
    open_jobs         = Job.query.filter_by(status="open").count()
    total_applications= Application.query.count()
    pending_verifications = VerificationRequest.query.filter_by(status="pending").count()
    hired_count       = Application.query.filter_by(status="hired").count()

    return ok({
        "users": {
            "total":             total_users,
            "employers":         total_employers,
            "employees":         total_employees,
            "verified_employers":verified_employers,
            "verified_employees":verified_employees,
        },
        "jobs": {
            "total": total_jobs,
            "open":  open_jobs,
        },
        "applications": {
            "total": total_applications,
            "hired": hired_count,
        },
        "verifications": {
            "pending": pending_verifications,
        },
    })


# ── List all users ─────────────────────────────────────────────────────────────

@admin_bp.get("/users")
@role_required("admin")
def list_users():
    page    = max(1, request.args.get("page",      1,  type=int))
    per_page= min(100, request.args.get("per_page", 30, type=int))
    role    = request.args.get("role")
    active  = request.args.get("is_active")

    query = User.query
    if role:
        query = query.filter_by(role=role)
    if active is not None:
        query = query.filter_by(is_active=(active.lower() == "true"))

    query = query.order_by(User.created_at.desc())
    result = paginate(query, page, per_page, lambda u: u.to_dict())
    return ok(result)


# ── Toggle user active state ──────────────────────────────────────────────────

@admin_bp.put("/users/<int:user_id>/toggle")
@role_required("admin")
def toggle_user(user_id):
    admin = current_user()
    if admin.id == user_id:
        return error("Admins cannot deactivate their own account.", 400)

    user = User.query.get(user_id)
    if not user:
        return not_found("User")

    user.is_active = not user.is_active
    db.session.commit()

    state = "activated" if user.is_active else "deactivated"
    return ok(user.to_dict(), f"User {state}.")


# ── Notifications for any user ────────────────────────────────────────────────

@admin_bp.get("/notifications/<int:user_id>")
@role_required("admin")
def user_notifications(user_id):
    user = User.query.get(user_id)
    if not user:
        return not_found("User")

    notifs = Notification.query.filter_by(user_id=user_id)\
                .order_by(Notification.created_at.desc()).limit(50).all()
    return ok([n.to_dict() for n in notifs])
