"""
utils/helpers.py – shared utilities used across route modules.
"""
from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request
from models import User


# ── Standardised JSON response helpers ────────────────────────────────────────

def ok(data=None, message="Success", status=200):
    body = {"success": True, "message": message}
    if data is not None:
        body["data"] = data
    return jsonify(body), status


def created(data=None, message="Created"):
    return ok(data, message, 201)


def error(message="An error occurred", status=400, errors=None):
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status


def not_found(resource="Resource"):
    return error(f"{resource} not found.", 404)


def forbidden(message="You do not have permission to perform this action."):
    return error(message, 403)


def server_error(message="Internal server error."):
    return error(message, 500)


# ── Role-based access decorators ──────────────────────────────────────────────

def _decode_identity():
    identity = get_jwt_identity()
    if isinstance(identity, str) and identity.isdigit():
        return int(identity)
    return identity


def role_required(*roles):
    """
    Decorator: verify JWT + check that the caller's role is in `roles`.
    Usage: @role_required('employer') or @role_required('employer', 'admin')
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user_id = _decode_identity()
            claims = get_jwt()
            user = User.query.get(user_id)
            if not user or not user.is_active:
                return error("Account not found or inactive.", 401)
            role = claims.get("role")
            if role not in roles:
                return forbidden()
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def current_user():
    """Return the User object for the current JWT identity (call inside JWT-protected route)."""
    identity = _decode_identity()
    return User.query.get(identity)


# ── Pagination helper ──────────────────────────────────────────────────────────

def paginate(query, page: int, per_page: int, schema_fn=None):
    """
    Run a paginated SQLAlchemy query and return a dict with items + meta.
    `schema_fn`: optional callable applied to each item (e.g. item.to_dict).
    """
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = [schema_fn(i) if schema_fn else i for i in pagination.items]
    return {
        "items":       items,
        "total":       pagination.total,
        "page":        pagination.page,
        "per_page":    pagination.per_page,
        "total_pages": pagination.pages,
        "has_next":    pagination.has_next,
        "has_prev":    pagination.has_prev,
    }
