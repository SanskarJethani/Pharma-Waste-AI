"""Authentication, password hashing, and role-based access decorators."""

from functools import wraps
from flask import abort, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-SHA256 via Werkzeug."""
    return generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return check_password_hash(password_hash, password)


def current_user() -> dict | None:
    """Return the active session user dictionary or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return {
        "id": user_id,
        "username": session.get("username"),
        "full_name": session.get("full_name"),
        "role": session.get("role"),
    }


def _is_api_request() -> bool:
    """Return True if the incoming request targets an API endpoint."""
    return request.path.startswith("/api/") or request.is_json


def login_required(view):
    """Require an authenticated session for page or API routes."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if _is_api_request():
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """Require an authenticated admin role for protected routes."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if _is_api_request():
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("auth.login", next=request.path))
        if session.get("role") != "admin":
            if _is_api_request():
                return jsonify({"error": "Administrator privileges required."}), 403
            abort(403)
        return view(*args, **kwargs)

    return wrapped
