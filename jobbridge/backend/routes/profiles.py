"""
routes/profiles.py – Profile management for employers and employees.

Endpoints:
  GET    /profiles/employer/<id>      – public employer profile
  PUT    /profiles/employer           – update own employer profile
  GET    /profiles/employee/<id>      – public employee profile
  PUT    /profiles/employee           – update own employee profile
  GET    /profiles/employee           – list/search employee profiles (employer/admin)
"""
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from extensions import db
from models import EmployerProfile, EmployeeProfile, Skill
from utils.helpers import ok, error, not_found, forbidden, paginate, current_user, role_required

profiles_bp = Blueprint("profiles", __name__, url_prefix="/profiles")


# ── Employer: get public profile ───────────────────────────────────────────────

@profiles_bp.get("/employer/<int:employer_id>")
def get_employer_profile(employer_id):
    # employer_id is the user ID, find the profile by user_id
    profile = EmployerProfile.query.filter_by(user_id=employer_id).first()
    if not profile:
        return not_found("Employer profile")
    data = profile.to_dict()
    data["job_count"] = len([j for j in profile.jobs if j.status == "open"])
    return ok(data)


# ── Employer: update own profile ──────────────────────────────────────────────

@profiles_bp.put("/employer")
@role_required("employer")
def update_employer_profile():
    user    = current_user()
    profile = user.employer_profile
    if not profile:
        return not_found("Employer profile")

    data = request.get_json(silent=True) or {}
    allowed = ["company_name", "industry", "company_size",
               "description", "website", "location", "logo_url"]

    for field in allowed:
        if field in data:
            setattr(profile, field, data[field])

    db.session.commit()
    return ok(profile.to_dict(), "Profile updated.")


# ── Employee: get public profile ──────────────────────────────────────────────

@profiles_bp.get("/employee/<int:employee_id>")
def get_employee_profile(employee_id):
    """
    Public endpoint to view employee profiles.
    employee_id is the user ID, find the profile by user_id.
    """
    profile = EmployeeProfile.query.filter_by(user_id=employee_id).first()
    if not profile:
        return not_found("Employee profile")
    return ok(profile.to_dict())


# ── Employee: update own profile ──────────────────────────────────────────────

@profiles_bp.put("/employee")
@role_required("employee")
def update_employee_profile():
    user    = current_user()
    profile = user.employee_profile
    if not profile:
        return not_found("Employee profile")

    data    = request.get_json(silent=True) or {}
    allowed = ["full_name", "title", "bio", "location", "phone",
               "linkedin_url", "portfolio_url", "avatar_url",
               "resume_url", "years_experience", "availability"]

    for field in allowed:
        if field in data:
            setattr(profile, field, data[field])

    # Handle skills list replacement
    if "skills" in data:
        skill_names = [s.strip().lower() for s in data["skills"] if isinstance(s, str)]
        skill_objs  = []
        for name in skill_names:
            skill = Skill.query.filter_by(name=name).first()
            if not skill:
                skill = Skill(name=name)
                db.session.add(skill)
            skill_objs.append(skill)
        db.session.flush()
        profile.skills = skill_objs

    db.session.commit()
    return ok(profile.to_dict(), "Profile updated.")


# ── Employee: list & search (employer / admin only) ───────────────────────────

@profiles_bp.get("/employees")
@role_required("employer", "admin")
def list_employees():
    """
    Query params:
      skill        – filter by skill name
      availability – filter by availability enum value
      location     – partial match on location
      min_exp      – minimum years of experience
      page, per_page
    """
    page        = max(1, request.args.get("page",     1,  type=int))
    per_page    = min(50, request.args.get("per_page", 20, type=int))
    skill_name  = request.args.get("skill")
    availability= request.args.get("availability")
    location    = request.args.get("location")
    min_exp     = request.args.get("min_exp", 0, type=int)

    query = EmployeeProfile.query.filter_by(verification_status="verified")

    if skill_name:
        query = query.join(EmployeeProfile.skills).filter(
            Skill.name.ilike(f"%{skill_name}%")
        )
    if availability:
        query = query.filter(EmployeeProfile.availability == availability)
    if location:
        query = query.filter(EmployeeProfile.location.ilike(f"%{location}%"))
    if min_exp:
        query = query.filter(EmployeeProfile.years_experience >= min_exp)

    result = paginate(query, page, per_page, lambda p: p.to_dict())
    return ok(result)
