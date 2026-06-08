"""
routes/applications.py – Job application lifecycle.

Endpoints:
  POST  /applications                        – employee submits application
  GET   /applications/mine                   – employee: own applications
  GET   /applications/job/<job_id>           – employer: all applications for a job
  GET   /applications/<id>                   – get single application (owner or employer)
  PUT   /applications/<id>/status            – employer updates application status
  PUT   /applications/<id>/withdraw          – employee withdraws application
"""
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from extensions import db
from models import Application, Job, EmployeeProfile, Notification
from utils.helpers import ok, created, error, not_found, forbidden, paginate, current_user, role_required

applications_bp = Blueprint("applications", __name__, url_prefix="/applications")

VALID_STATUSES = {
    "submitted", "under_review", "shortlisted",
    "interview", "offered", "hired", "rejected"
}


def _notify(user_id: int, notif_type: str, title: str, body: str, ref_id: int = None):
    """Helper: create a Notification record."""
    n = Notification(user_id=user_id, type=notif_type,
                     title=title, body=body, reference_id=ref_id)
    db.session.add(n)


# ── Submit application ────────────────────────────────────────────────────────

@applications_bp.post("")
@role_required("employee")
def submit_application():
    """
    Body: { job_id, cover_letter (optional), resume_snapshot (optional URL) }
    """
    user    = current_user()
    profile = user.employee_profile
    if not profile:
        return error("Employee profile not found.", 404)

    data         = request.get_json(silent=True) or {}
    job_id       = data.get("job_id")
    cover_letter = data.get("cover_letter", "").strip()
    resume_snap  = data.get("resume_snapshot") or profile.resume_url

    if not job_id:
        return error("job_id is required.", 422)

    job = Job.query.get(job_id)
    if not job:
        return not_found("Job")
    if job.status != "open":
        return error("This job is no longer accepting applications.", 400)

    # Duplicate check
    exists = Application.query.filter_by(
        job_id=job_id, employee_id=profile.id
    ).first()
    if exists:
        return error("You have already applied for this job.", 409)

    app = Application(
        job_id          = job_id,
        employee_id     = profile.id,
        cover_letter    = cover_letter or None,
        resume_snapshot = resume_snap,
        status          = "submitted",
    )
    db.session.add(app)
    db.session.flush()

    # Notify employer
    _notify(
        user_id   = job.employer.user_id,
        notif_type= "new_application",
        title     = f'New application for "{job.title}"',
        body      = f"{profile.full_name} has applied for your job posting.",
        ref_id    = app.id,
    )

    db.session.commit()
    return created(app.to_dict(), "Application submitted successfully.")


# ── Employee: own applications ────────────────────────────────────────────────

@applications_bp.get("/mine")
@role_required("employee")
def my_applications():
    user    = current_user()
    profile = user.employee_profile
    page    = max(1, request.args.get("page",     1,  type=int))
    per_page= min(50, request.args.get("per_page", 20, type=int))
    status  = request.args.get("status")

    query = Application.query.filter_by(employee_id=profile.id)
    if status:
        query = query.filter(Application.status == status)
    query = query.order_by(Application.applied_at.desc())

    result = paginate(query, page, per_page,
                      lambda a: a.to_dict(include_employee=False))
    return ok(result)


# ── Employer: applications for a job ─────────────────────────────────────────

@applications_bp.get("/job/<int:job_id>")
@role_required("employer", "admin")
def job_applications(job_id):
    user = current_user()
    job  = Job.query.get(job_id)

    if not job:
        return not_found("Job")
    if user.role == "employer" and job.employer_id != user.employer_profile.id:
        return forbidden()

    page    = max(1, request.args.get("page",     1,  type=int))
    per_page= min(50, request.args.get("per_page", 20, type=int))
    status  = request.args.get("status")

    query = Application.query.filter_by(job_id=job_id)
    if status:
        query = query.filter(Application.status == status)
    query = query.order_by(Application.applied_at.desc())

    result = paginate(query, page, per_page,
                      lambda a: a.to_dict(include_job=False))
    return ok(result)


# ── Single application detail ─────────────────────────────────────────────────

@applications_bp.get("/<int:app_id>")
@jwt_required()
def get_application(app_id):
    user = current_user()
    app  = Application.query.get(app_id)
    if not app:
        return not_found("Application")

    # Access control: employee sees own, employer sees those for their jobs
    if user.role == "employee":
        if app.employee_id != user.employee_profile.id:
            return forbidden()
    elif user.role == "employer":
        if app.job.employer_id != user.employer_profile.id:
            return forbidden()

    return ok(app.to_dict())


# ── Employer: update application status ──────────────────────────────────────

@applications_bp.put("/<int:app_id>/status")
@role_required("employer")
def update_status(app_id):
    """
    Body: { status: 'under_review' | 'shortlisted' | 'interview' |
                    'offered' | 'hired' | 'rejected',
            notes: str (optional) }
    """
    user = current_user()
    app  = Application.query.get(app_id)

    if not app:
        return not_found("Application")
    if app.job.employer_id != user.employer_profile.id:
        return forbidden()

    data       = request.get_json(silent=True) or {}
    new_status = data.get("status", "").strip()
    notes      = data.get("notes", "").strip()

    if new_status not in VALID_STATUSES:
        return error(f"Invalid status. Allowed: {', '.join(VALID_STATUSES)}", 422)
    if app.status == "withdrawn":
        return error("Cannot update a withdrawn application.", 400)

    app.status = new_status
    if notes:
        app.employer_notes = notes

    # Notify employee
    status_labels = {
        "under_review": "is under review",
        "shortlisted":  "has been shortlisted 🎉",
        "interview":    "has moved to the interview stage 🗓️",
        "offered":      "has received a job offer! 🎊",
        "hired":        "— congratulations, you're hired! 🎉",
        "rejected":     "was not selected this time.",
    }
    label = status_labels.get(new_status, f"status changed to {new_status}")
    _notify(
        user_id   = app.employee.user_id,
        notif_type= "application_status",
        title     = f'Your application for "{app.job.title}" {label}',
        body      = notes or None,
        ref_id    = app.id,
    )

    db.session.commit()
    return ok(app.to_dict(), "Application status updated.")


# ── Employee: withdraw application ────────────────────────────────────────────

@applications_bp.put("/<int:app_id>/withdraw")
@role_required("employee")
def withdraw_application(app_id):
    user = current_user()
    app  = Application.query.get(app_id)

    if not app:
        return not_found("Application")
    if app.employee_id != user.employee_profile.id:
        return forbidden()
    if app.status in ("hired", "rejected", "withdrawn"):
        return error(f"Cannot withdraw an application with status '{app.status}'.", 400)

    app.status = "withdrawn"

    _notify(
        user_id   = app.job.employer.user_id,
        notif_type= "application_withdrawn",
        title     = f'Application withdrawn for "{app.job.title}"',
        body      = f"{app.employee.full_name} has withdrawn their application.",
        ref_id    = app.id,
    )

    db.session.commit()
    return ok(message="Application withdrawn.")
