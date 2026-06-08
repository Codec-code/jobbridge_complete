"""
routes/verification.py – Identity / credential verification flow.

Endpoints:
  POST  /verification/submit              – user submits a document
  GET   /verification/my-requests         – user views own submissions
  GET   /verification/requests            – admin: all pending requests
  PUT   /verification/requests/<id>/review – admin: approve or reject
"""
from datetime import datetime
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from extensions import db
from models import VerificationRequest, EmployerProfile, EmployeeProfile
from utils.helpers import ok, created, error, not_found, forbidden, paginate, current_user, role_required

verification_bp = Blueprint("verification", __name__, url_prefix="/verification")

VALID_DOC_TYPES = {"national_id", "passport", "business_reg",
                   "tax_cert", "degree", "work_permit"}


# ── Submit document ───────────────────────────────────────────────────────────

@verification_bp.post("/submit")
@jwt_required()
def submit_document():
    """
    Body: { document_type: str, document_url: str }
    Employees and employers both use this endpoint.
    """
    user = current_user()
    data = request.get_json(silent=True) or {}

    doc_type = data.get("document_type", "").strip()
    doc_url  = data.get("document_url",  "").strip()

    if doc_type not in VALID_DOC_TYPES:
        return error(f"Invalid document_type. Allowed: {', '.join(VALID_DOC_TYPES)}", 422)
    if not doc_url:
        return error("document_url is required.", 422)

    # Allow re-submission only if previous was rejected
    existing = VerificationRequest.query.filter_by(
        user_id=user.id, document_type=doc_type, status="pending"
    ).first()
    if existing:
        return error("A pending verification request of this type already exists.", 409)

    vr = VerificationRequest(
        user_id       = user.id,
        document_type = doc_type,
        document_url  = doc_url,
    )
    db.session.add(vr)

    # Set profile status to 'pending'
    if user.role == "employer" and user.employer_profile:
        user.employer_profile.verification_status = "pending"
    elif user.role == "employee" and user.employee_profile:
        user.employee_profile.verification_status = "pending"

    db.session.commit()
    return created(vr.to_dict(), "Verification request submitted.")


# ── User: own requests ────────────────────────────────────────────────────────

@verification_bp.get("/my-requests")
@jwt_required()
def my_requests():
    user = current_user()
    reqs = VerificationRequest.query.filter_by(user_id=user.id)\
              .order_by(VerificationRequest.submitted_at.desc()).all()
    return ok([r.to_dict() for r in reqs])


# ── Admin: list pending requests ──────────────────────────────────────────────

@verification_bp.get("/requests")
@role_required("admin")
def list_requests():
    page    = max(1, request.args.get("page",     1,  type=int))
    per_page= min(50, request.args.get("per_page", 20, type=int))
    status  = request.args.get("status", "pending")

    query = VerificationRequest.query.filter_by(status=status)\
               .order_by(VerificationRequest.submitted_at.asc())

    result = paginate(query, page, per_page, lambda r: r.to_dict())
    return ok(result)


# ── Admin: approve or reject ──────────────────────────────────────────────────

@verification_bp.put("/requests/<int:req_id>/review")
@role_required("admin")
def review_request(req_id):
    """
    Body: { decision: 'approved' | 'rejected', notes: str (optional) }
    """
    admin = current_user()
    vr    = VerificationRequest.query.get(req_id)
    if not vr:
        return not_found("Verification request")
    if vr.status != "pending":
        return error("This request has already been reviewed.", 400)

    data     = request.get_json(silent=True) or {}
    decision = data.get("decision", "").strip()
    notes    = data.get("notes", "").strip()

    if decision not in ("approved", "rejected"):
        return error("decision must be 'approved' or 'rejected'.", 422)

    vr.status      = decision
    vr.admin_notes = notes or None
    vr.reviewed_at = datetime.utcnow()
    vr.reviewed_by = admin.id

    # Update the profile verification status accordingly
    target_user = vr.user
    new_status  = "verified" if decision == "approved" else "rejected"

    if target_user.role == "employer" and target_user.employer_profile:
        target_user.employer_profile.verification_status = new_status
        if decision == "approved":
            target_user.employer_profile.verified_at = datetime.utcnow()
    elif target_user.role == "employee" and target_user.employee_profile:
        target_user.employee_profile.verification_status = new_status
        if decision == "approved":
            target_user.employee_profile.verified_at = datetime.utcnow()

    db.session.commit()
    return ok(vr.to_dict(), f"Request {decision}.")
