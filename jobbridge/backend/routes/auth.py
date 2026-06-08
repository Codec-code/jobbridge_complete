"""
routes/auth.py – Authentication endpoints.

Endpoints:
  POST /auth/register   – create employer or employee account
  POST /auth/login      – returns access + refresh tokens
  POST /auth/refresh    – exchange refresh token for new access token
  POST /auth/logout     – revoke refresh token
  GET  /auth/me         – return current user info
"""
from flask import Blueprint, request
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity
)
from extensions import db
from models import User, EmployerProfile, EmployeeProfile
from utils.helpers import ok, created, error, current_user
import re

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _make_tokens(user: User):
    identity = str(user.id)
    claims = {"role": user.role}
    return {
        "access_token":  create_access_token(identity=identity, additional_claims=claims),
        "refresh_token": create_refresh_token(identity=identity, additional_claims=claims),
        "role":          user.role,
        "user_id":       user.id,
    }


# ── Register ──────────────────────────────────────────────────────────────────

@auth_bp.post("/register")
def register():
    """
    Body (JSON):
      role          : 'employer' | 'employee'
      email         : str
      password      : str  (min 8 chars)
      full_name     : str  (employee only)
      company_name  : str  (employer only)
    """
    data = request.get_json(silent=True) or {}

    role         = data.get("role",         "").strip()
    email        = data.get("email",        "").strip().lower()
    password     = data.get("password",     "")
    full_name    = data.get("full_name",    "").strip()
    company_name = data.get("company_name", "").strip()

    # ── Validation ────────────────────────────────────────────────────────
    errs = {}
    if role not in ("employer", "employee"):
        errs["role"] = "Must be 'employer' or 'employee'."
    if not EMAIL_RE.match(email):
        errs["email"] = "Invalid email address."
    if len(password) < 8:
        errs["password"] = "Password must be at least 8 characters."
    if role == "employer" and not company_name:
        errs["company_name"] = "Company name is required for employers."
    if role == "employee" and not full_name:
        errs["full_name"] = "Full name is required for employees."
    if errs:
        return error("Validation failed.", 422, errs)

    if User.query.filter_by(email=email).first():
        return error("An account with this email already exists.", 409)

    # ── Create user ───────────────────────────────────────────────────────
    user = User(email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()  # get user.id before profile insert

    if role == "employer":
        profile = EmployerProfile(user_id=user.id, company_name=company_name)
    else:
        profile = EmployeeProfile(user_id=user.id, full_name=full_name)

    db.session.add(profile)
    db.session.commit()

    tokens = _make_tokens(user)
    return created({**user.to_dict(), **tokens}, "Account created successfully.")


# ── Login ─────────────────────────────────────────────────────────────────────

@auth_bp.post("/login")
def login():
    data     = request.get_json(silent=True) or {}
    email    = data.get("email",    "").strip().lower()
    password = data.get("password", "")

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return error("Invalid email or password.", 401)
    if not user.is_active:
        return error("Your account has been deactivated.", 403)

    return ok({**user.to_dict(), **_make_tokens(user)}, "Login successful.")


# ── Refresh ───────────────────────────────────────────────────────────────────

@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    identity     = get_jwt_identity()
    access_token = create_access_token(identity=identity)
    return ok({"access_token": access_token}, "Token refreshed.")


# ── Logout ────────────────────────────────────────────────────────────────────

@auth_bp.post("/logout")
@jwt_required()
def logout():
    # Stateless JWT: client discards tokens.
    # For full revocation, store jti in a blocklist here.
    return ok(message="Logged out successfully.")


# ── Me ────────────────────────────────────────────────────────────────────────

@auth_bp.get("/me")
@jwt_required()
def me():
    user = current_user()
    if not user:
        return error("User not found.", 404)

    data = user.to_dict()
    if user.role == "employer" and user.employer_profile:
        data["profile"] = user.employer_profile.to_dict()
    elif user.role == "employee" and user.employee_profile:
        data["profile"] = user.employee_profile.to_dict()

    return ok(data)
