"""Authentication routes (login, logout) with secure password hashing."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database.db import get_db
from utils.audit import log_activity
from utils.auth import verify_password
from utils.validators import require_non_empty

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a user and establish a role-scoped session."""
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))

    error = None
    if request.method == "POST":
        try:
            username = require_non_empty(request.form.get("username", ""), "Username", max_len=64)
            password = require_non_empty(request.form.get("password", ""), "Password", max_len=128)
        except ValueError as exc:
            error = str(exc)
            return render_template("login.html", error=error), 400

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user is None or not verify_password(user["password_hash"], password):
            error = "Invalid username or password."
            return render_template("login.html", error=error), 401

        if not user["is_active"]:
            error = "This account is deactivated. Contact an administrator."
            return render_template("login.html", error=error), 403

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]

        log_activity(
            db,
            username=user["username"],
            user_role=user["role"],
            module="Authentication",
            action="LOGIN",
            entity_type="user",
            entity_id=user["username"],
            details=f"User '{user['username']}' ({user['role']}) signed in.",
        )

        next_url = request.args.get("next")
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for("main.dashboard"))

    return render_template("login.html", error=error)


@auth_bp.route("/logout")
def logout():
    """Clear the active session and record logout activity."""
    if session.get("user_id"):
        db = get_db()
        log_activity(
            db,
            username=session.get("username", "unknown"),
            user_role=session.get("role", "user"),
            module="Authentication",
            action="LOGOUT",
            entity_type="user",
            entity_id=session.get("username", "unknown"),
            details=f"User '{session.get('username')}' signed out.",
        )
    session.clear()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("auth.login"))
