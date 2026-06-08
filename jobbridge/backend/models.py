"""
models.py – SQLAlchemy ORM models for JobBridge.
Every table defined in schema.sql is mirrored here.
"""
from datetime import datetime
from extensions import db
import bcrypt


# ─────────────────────────────────────────────────────────────────────────────
#  Association tables (many-to-many, no extra columns)
# ─────────────────────────────────────────────────────────────────────────────

employee_skills = db.Table(
    "employee_skills",
    db.Column("employee_id", db.Integer, db.ForeignKey("employee_profiles.id", ondelete="CASCADE"), primary_key=True),
    db.Column("skill_id",    db.Integer, db.ForeignKey("skills.id",            ondelete="CASCADE"), primary_key=True),
)

job_skills = db.Table(
    "job_skills",
    db.Column("job_id",   db.Integer, db.ForeignKey("jobs.id",   ondelete="CASCADE"), primary_key=True),
    db.Column("skill_id", db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)


# ─────────────────────────────────────────────────────────────────────────────
#  1. User  (auth layer – role-based)
# ─────────────────────────────────────────────────────────────────────────────

class User(db.Model):
    __tablename__ = "users"

    id             = db.Column(db.Integer,      primary_key=True, autoincrement=True)
    email          = db.Column(db.String(255),  nullable=False, unique=True)
    password_hash  = db.Column(db.String(255),  nullable=False)
    role           = db.Column(db.Enum("employer", "employee", "admin"), nullable=False)
    is_active      = db.Column(db.Boolean,      default=True)
    email_verified = db.Column(db.Boolean,      default=False)
    created_at     = db.Column(db.DateTime,     default=datetime.utcnow)
    updated_at     = db.Column(db.DateTime,     default=datetime.utcnow, onupdate=datetime.utcnow)

    # ── Relationships ──────────────────────────────────────────────────────
    employer_profile  = db.relationship("EmployerProfile",  back_populates="user", uselist=False, cascade="all, delete-orphan")
    employee_profile  = db.relationship("EmployeeProfile",  back_populates="user", uselist=False, cascade="all, delete-orphan")
    verifications     = db.relationship("VerificationRequest", foreign_keys="VerificationRequest.user_id", back_populates="user", cascade="all, delete-orphan")
    notifications     = db.relationship("Notification",     back_populates="user", cascade="all, delete-orphan")
    refresh_tokens    = db.relationship("RefreshToken",      back_populates="user", cascade="all, delete-orphan")

    # ── Password helpers ───────────────────────────────────────────────────
    def set_password(self, raw_password: str):
        self.password_hash = bcrypt.hashpw(
            raw_password.encode("utf-8"),
            bcrypt.gensalt(rounds=12)
        ).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        return bcrypt.checkpw(
            raw_password.encode("utf-8"),
            self.password_hash.encode("utf-8")
        )

    def to_dict(self):
        return {
            "id":             self.id,
            "email":          self.email,
            "role":           self.role,
            "is_active":      self.is_active,
            "email_verified": self.email_verified,
            "created_at":     self.created_at.isoformat(),
        }


# ─────────────────────────────────────────────────────────────────────────────
#  2. Employer Profile
# ─────────────────────────────────────────────────────────────────────────────

class EmployerProfile(db.Model):
    __tablename__ = "employer_profiles"

    id                  = db.Column(db.Integer,    primary_key=True, autoincrement=True)
    user_id             = db.Column(db.Integer,    db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    company_name        = db.Column(db.String(255), nullable=False)
    industry            = db.Column(db.String(100))
    company_size        = db.Column(db.Enum("1-10","11-50","51-200","201-500","500+"))
    description         = db.Column(db.Text)
    website             = db.Column(db.String(255))
    location            = db.Column(db.String(255))
    logo_url            = db.Column(db.String(500))
    verification_status = db.Column(db.Enum("pending","verified","rejected","unverified"), default="unverified")
    verified_at         = db.Column(db.DateTime)
    created_at          = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at          = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user  = db.relationship("User", back_populates="employer_profile")
    jobs  = db.relationship("Job",  back_populates="employer", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id":                  self.id,
            "user_id":             self.user_id,
            "company_name":        self.company_name,
            "industry":            self.industry,
            "company_size":        self.company_size,
            "description":         self.description,
            "website":             self.website,
            "location":            self.location,
            "logo_url":            self.logo_url,
            "verification_status": self.verification_status,
            "verified_at":         self.verified_at.isoformat() if self.verified_at else None,
        }


# ─────────────────────────────────────────────────────────────────────────────
#  3. Employee Profile
# ─────────────────────────────────────────────────────────────────────────────

class EmployeeProfile(db.Model):
    __tablename__ = "employee_profiles"

    id                  = db.Column(db.Integer,    primary_key=True, autoincrement=True)
    user_id             = db.Column(db.Integer,    db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    full_name           = db.Column(db.String(255), nullable=False)
    title               = db.Column(db.String(150))
    bio                 = db.Column(db.Text)
    location            = db.Column(db.String(255))
    phone               = db.Column(db.String(30))
    linkedin_url        = db.Column(db.String(500))
    portfolio_url       = db.Column(db.String(500))
    avatar_url          = db.Column(db.String(500))
    resume_url          = db.Column(db.String(500))
    years_experience    = db.Column(db.SmallInteger, default=0)
    availability        = db.Column(db.Enum("immediately","within_1_month","not_looking"), default="immediately")
    verification_status = db.Column(db.Enum("pending","verified","rejected","unverified"), default="unverified")
    verified_at         = db.Column(db.DateTime)
    created_at          = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at          = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user         = db.relationship("User",        back_populates="employee_profile")
    skills       = db.relationship("Skill",       secondary=employee_skills, back_populates="employees")
    applications = db.relationship("Application", back_populates="employee", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id":                  self.id,
            "user_id":             self.user_id,
            "full_name":           self.full_name,
            "title":               self.title,
            "bio":                 self.bio,
            "location":            self.location,
            "years_experience":    self.years_experience,
            "availability":        self.availability,
            "skills":              [s.name for s in self.skills],
            "verification_status": self.verification_status,
            "avatar_url":          self.avatar_url,
            "resume_url":          self.resume_url,
            "linkedin_url":        self.linkedin_url,
            "portfolio_url":       self.portfolio_url,
        }


# ─────────────────────────────────────────────────────────────────────────────
#  4. Skill
# ─────────────────────────────────────────────────────────────────────────────

class Skill(db.Model):
    __tablename__ = "skills"

    id   = db.Column(db.Integer,    primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, unique=True)

    employees = db.relationship("EmployeeProfile", secondary=employee_skills, back_populates="skills")
    jobs      = db.relationship("Job",             secondary=job_skills,      back_populates="skills")


# ─────────────────────────────────────────────────────────────────────────────
#  5. Job
# ─────────────────────────────────────────────────────────────────────────────

class Job(db.Model):
    __tablename__ = "jobs"

    id               = db.Column(db.Integer,    primary_key=True, autoincrement=True)
    employer_id      = db.Column(db.Integer,    db.ForeignKey("employer_profiles.id", ondelete="CASCADE"), nullable=False)
    title            = db.Column(db.String(255), nullable=False)
    description      = db.Column(db.Text,        nullable=False)
    requirements     = db.Column(db.Text)
    benefits         = db.Column(db.Text)
    location         = db.Column(db.String(255))
    job_type         = db.Column(db.Enum("full_time","part_time","contract","internship","remote"), default="full_time")
    salary_min       = db.Column(db.Numeric(12, 2))
    salary_max       = db.Column(db.Numeric(12, 2))
    salary_currency  = db.Column(db.String(10),  default="USD")
    experience_level = db.Column(db.Enum("entry","mid","senior","lead","executive"), default="mid")
    status           = db.Column(db.Enum("draft","open","closed","filled"), default="open")
    deadline         = db.Column(db.Date)
    views            = db.Column(db.Integer, default=0)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at       = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    employer     = db.relationship("EmployerProfile", back_populates="jobs")
    skills       = db.relationship("Skill",           secondary=job_skills, back_populates="jobs")
    applications = db.relationship("Application",     back_populates="job", cascade="all, delete-orphan")

    def to_dict(self, include_employer=True):
        data = {
            "id":               self.id,
            "title":            self.title,
            "description":      self.description,
            "requirements":     self.requirements,
            "benefits":         self.benefits,
            "location":         self.location,
            "job_type":         self.job_type,
            "salary_min":       float(self.salary_min) if self.salary_min else None,
            "salary_max":       float(self.salary_max) if self.salary_max else None,
            "salary_currency":  self.salary_currency,
            "experience_level": self.experience_level,
            "status":           self.status,
            "deadline":         self.deadline.isoformat() if self.deadline else None,
            "views":            self.views,
            "skills":           [s.name for s in self.skills],
            "created_at":       self.created_at.isoformat(),
        }
        if include_employer:
            data["employer"] = {
                "id":                  self.employer.id,
                "company_name":        self.employer.company_name,
                "logo_url":            self.employer.logo_url,
                "verification_status": self.employer.verification_status,
            }
        return data


# ─────────────────────────────────────────────────────────────────────────────
#  6. Application
# ─────────────────────────────────────────────────────────────────────────────

class Application(db.Model):
    __tablename__ = "applications"

    id               = db.Column(db.Integer, primary_key=True, autoincrement=True)
    job_id           = db.Column(db.Integer, db.ForeignKey("jobs.id",             ondelete="CASCADE"), nullable=False)
    employee_id      = db.Column(db.Integer, db.ForeignKey("employee_profiles.id", ondelete="CASCADE"), nullable=False)
    cover_letter     = db.Column(db.Text)
    resume_snapshot  = db.Column(db.String(500))
    status           = db.Column(
        db.Enum("submitted","under_review","shortlisted","interview","offered","hired","rejected","withdrawn"),
        default="submitted"
    )
    employer_notes   = db.Column(db.Text)
    applied_at       = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at       = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("job_id", "employee_id", name="uq_application"),)

    job      = db.relationship("Job",             back_populates="applications")
    employee = db.relationship("EmployeeProfile", back_populates="applications")

    def to_dict(self, include_job=True, include_employee=True):
        data = {
            "id":              self.id,
            "status":          self.status,
            "cover_letter":    self.cover_letter,
            "resume_snapshot": self.resume_snapshot,
            "employer_notes":  self.employer_notes,
            "applied_at":      self.applied_at.isoformat(),
            "updated_at":      self.updated_at.isoformat(),
        }
        if include_job:
            data["job"] = {"id": self.job.id, "title": self.job.title}
        if include_employee:
            data["employee"] = self.employee.to_dict()
        return data


# ─────────────────────────────────────────────────────────────────────────────
#  7. Verification Request
# ─────────────────────────────────────────────────────────────────────────────

class VerificationRequest(db.Model):
    __tablename__ = "verification_requests"

    id            = db.Column(db.Integer,   primary_key=True, autoincrement=True)
    user_id       = db.Column(db.Integer,   db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    document_type = db.Column(db.Enum("national_id","passport","business_reg","tax_cert","degree","work_permit"), nullable=False)
    document_url  = db.Column(db.String(500), nullable=False)
    status        = db.Column(db.Enum("pending","approved","rejected"), default="pending")
    admin_notes   = db.Column(db.Text)
    submitted_at  = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at   = db.Column(db.DateTime)
    reviewed_by   = db.Column(db.Integer,  db.ForeignKey("users.id", ondelete="SET NULL"))

    user = db.relationship("User", foreign_keys=[user_id], back_populates="verifications")

    def to_dict(self):
        return {
            "id":            self.id,
            "user_id":       self.user_id,
            "document_type": self.document_type,
            "document_url":  self.document_url,
            "status":        self.status,
            "admin_notes":   self.admin_notes,
            "submitted_at":  self.submitted_at.isoformat(),
            "reviewed_at":   self.reviewed_at.isoformat() if self.reviewed_at else None,
        }


# ─────────────────────────────────────────────────────────────────────────────
#  8. Notification
# ─────────────────────────────────────────────────────────────────────────────

class Notification(db.Model):
    __tablename__ = "notifications"

    id           = db.Column(db.Integer,    primary_key=True, autoincrement=True)
    user_id      = db.Column(db.Integer,    db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type         = db.Column(db.String(60), nullable=False)
    title        = db.Column(db.String(255), nullable=False)
    body         = db.Column(db.Text)
    is_read      = db.Column(db.Boolean,    default=False)
    reference_id = db.Column(db.Integer)
    created_at   = db.Column(db.DateTime,   default=datetime.utcnow)

    user = db.relationship("User", back_populates="notifications")

    def to_dict(self):
        return {
            "id":           self.id,
            "type":         self.type,
            "title":        self.title,
            "body":         self.body,
            "is_read":      self.is_read,
            "reference_id": self.reference_id,
            "created_at":   self.created_at.isoformat(),
        }


# ─────────────────────────────────────────────────────────────────────────────
#  9. Refresh Token
# ─────────────────────────────────────────────────────────────────────────────

class RefreshToken(db.Model):
    __tablename__ = "refresh_tokens"

    id         = db.Column(db.Integer,    primary_key=True, autoincrement=True)
    user_id    = db.Column(db.Integer,    db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = db.Column(db.String(255), nullable=False, unique=True)
    expires_at = db.Column(db.DateTime,   nullable=False)
    revoked    = db.Column(db.Boolean,    default=False)
    created_at = db.Column(db.DateTime,   default=datetime.utcnow)

    user = db.relationship("User", back_populates="refresh_tokens")
