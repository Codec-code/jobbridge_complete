"""
routes/jobs.py – Job posting management and search.

Endpoints:
  POST   /jobs                – employer creates a job
  GET    /jobs                – public job board (search + filter)
  GET    /jobs/<id>           – public job detail
  PUT    /jobs/<id>           – employer updates own job
  DELETE /jobs/<id>           – employer closes/deletes own job
  GET    /jobs/mine           – employer's own job listings
"""
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import Job, Skill, EmployerProfile
from utils.helpers import ok, created, error, not_found, forbidden, paginate, current_user, role_required

jobs_bp = Blueprint("jobs", __name__, url_prefix="/jobs")


def _resolve_skills(skill_names: list) -> list:
    """Return Skill ORM objects from a list of name strings, creating missing ones."""
    objs = []
    for raw in skill_names:
        name = raw.strip().lower()
        if not name:
            continue
        skill = Skill.query.filter_by(name=name).first()
        if not skill:
            skill = Skill(name=name)
            db.session.add(skill)
        objs.append(skill)
    db.session.flush()
    return objs


# ── Create job ────────────────────────────────────────────────────────────────

@jobs_bp.post("")
@role_required("employer")
def create_job():
    """
    Required body fields: title, description
    Optional: requirements, benefits, location, job_type, salary_min,
              salary_max, salary_currency, experience_level, deadline, skills[]
    """
    user    = current_user()
    profile = user.employer_profile
    if not profile:
        return error("Employer profile not found.", 404)

    data = request.get_json(silent=True) or {}

    title       = data.get("title", "").strip()
    description = data.get("description", "").strip()

    if not title:
        return error("Job title is required.", 422)
    if not description:
        return error("Job description is required.", 422)

    job = Job(
        employer_id      = profile.id,
        title            = title,
        description      = description,
        requirements     = data.get("requirements"),
        benefits         = data.get("benefits"),
        location         = data.get("location"),
        job_type         = data.get("job_type", "full_time"),
        salary_min       = data.get("salary_min"),
        salary_max       = data.get("salary_max"),
        salary_currency  = data.get("salary_currency", "USD"),
        experience_level = data.get("experience_level", "mid"),
        status           = data.get("status", "open"),
        deadline         = data.get("deadline"),
    )

    if "skills" in data:
        job.skills = _resolve_skills(data["skills"])

    db.session.add(job)
    db.session.commit()
    return created(job.to_dict(), "Job posted successfully.")


# ── Public job board (search + filter) ────────────────────────────────────────

@jobs_bp.get("")
def list_jobs():
    """
    Query params:
      q              – full-text keyword search on title/description
      job_type       – full_time | part_time | contract | internship | remote
      experience_level – entry | mid | senior | lead | executive
      location       – partial match
      skill          – filter by required skill
      salary_min     – minimum salary
      employer_id    – filter by employer
      page, per_page
    """
    page             = max(1, request.args.get("page",      1,  type=int))
    per_page         = min(50, request.args.get("per_page", 20, type=int))
    keyword          = request.args.get("q")
    job_type         = request.args.get("job_type")
    experience_level = request.args.get("experience_level")
    location         = request.args.get("location")
    skill_name       = request.args.get("skill")
    salary_min       = request.args.get("salary_min", type=float)
    employer_id      = request.args.get("employer_id", type=int)

    query = Job.query.filter_by(status="open")

    if keyword:
        query = query.filter(
            db.or_(
                Job.title.ilike(f"%{keyword}%"),
                Job.description.ilike(f"%{keyword}%"),
                Job.requirements.ilike(f"%{keyword}%"),
            )
        )
    if job_type:
        query = query.filter(Job.job_type == job_type)
    if experience_level:
        query = query.filter(Job.experience_level == experience_level)
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    if skill_name:
        query = query.join(Job.skills).filter(Skill.name.ilike(f"%{skill_name}%"))
    if salary_min:
        query = query.filter(Job.salary_min >= salary_min)
    if employer_id:
        query = query.filter(Job.employer_id == employer_id)

    query = query.order_by(Job.created_at.desc())
    result = paginate(query, page, per_page, lambda j: j.to_dict())
    return ok(result)


# ── Employer: own job listings ────────────────────────────────────────────────

@jobs_bp.get("/mine")
@role_required("employer")
def my_jobs():
    user    = current_user()
    profile = user.employer_profile
    page    = max(1, request.args.get("page",     1,  type=int))
    per_page= min(50, request.args.get("per_page", 20, type=int))
    status  = request.args.get("status")

    query = Job.query.filter_by(employer_id=profile.id)
    if status:
        query = query.filter(Job.status == status)
    query = query.order_by(Job.created_at.desc())

    result = paginate(query, page, per_page, lambda j: j.to_dict())
    return ok(result)


# ── Job detail ────────────────────────────────────────────────────────────────

@jobs_bp.get("/<int:job_id>")
def get_job(job_id):
    job = Job.query.get(job_id)
    if not job:
        return not_found("Job")

    # Increment view count
    job.views += 1
    db.session.commit()

    data = job.to_dict()
    data["application_count"] = len(job.applications)
    return ok(data)


# ── Employer: update own job ──────────────────────────────────────────────────

@jobs_bp.put("/<int:job_id>")
@role_required("employer")
def update_job(job_id):
    user = current_user()
    job  = Job.query.get(job_id)

    if not job:
        return not_found("Job")
    if job.employer_id != user.employer_profile.id:
        return forbidden("You can only edit your own job postings.")

    data    = request.get_json(silent=True) or {}
    allowed = ["title", "description", "requirements", "benefits", "location",
               "job_type", "salary_min", "salary_max", "salary_currency",
               "experience_level", "status", "deadline"]

    for field in allowed:
        if field in data:
            setattr(job, field, data[field])

    if "skills" in data:
        job.skills = _resolve_skills(data["skills"])

    db.session.commit()
    return ok(job.to_dict(), "Job updated.")


# ── Employer: close / delete own job ─────────────────────────────────────────

@jobs_bp.delete("/<int:job_id>")
@role_required("employer", "admin")
def delete_job(job_id):
    user = current_user()
    job  = Job.query.get(job_id)

    if not job:
        return not_found("Job")

    # Employers can only close their own; admins can delete any
    if user.role == "employer":
        if job.employer_id != user.employer_profile.id:
            return forbidden()
        job.status = "closed"
        db.session.commit()
        return ok(message="Job closed.")
    else:
        db.session.delete(job)
        db.session.commit()
        return ok(message="Job deleted.")
