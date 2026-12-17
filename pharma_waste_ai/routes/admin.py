"""Admin Panel routes: user management, dataset browser, activity logs, module monitor."""

from __future__ import annotations

import sqlite3
from flask import Blueprint, jsonify, render_template, request, session
from database.db import get_db
from database.seed import seed_database
from ml_models.clinical_trials import get_clinical_metadata
from ml_models.drug_discovery import get_drug_discovery_model
from ml_models.manufacturing_quality import get_manufacturing_model
from ml_models.pharmacovigilance import get_pharmacovigilance_metadata
from ml_models.supply_chain import get_supply_chain_metadata
from utils.audit import log_activity, utc_now_iso
from utils.auth import admin_required, hash_password
from utils.validators import require_non_empty

admin_bp = Blueprint("admin", __name__)

ALLOWED_DATASETS = {
    "compounds": "SELECT * FROM compounds ORDER BY id DESC",
    "trial_criteria": "SELECT * FROM trial_criteria ORDER BY id DESC",
    "sample_patients": "SELECT * FROM sample_patients ORDER BY id DESC",
    "batches": "SELECT * FROM batches ORDER BY id DESC",
    "safety_reports": "SELECT * FROM safety_reports ORDER BY id DESC",
    "inventory": "SELECT * FROM inventory ORDER BY id DESC",
    "sales_history": "SELECT * FROM sales_history ORDER BY sku_code, month_index LIMIT 120",
}


def _build_monitor_payload(db) -> list[dict]:
    """Build real-time health, row counts, and human-review coverage per module."""
    specs = [
        ("Drug Discovery", "compounds", get_drug_discovery_model().get_metadata()),
        ("Clinical Trials", "sample_patients", get_clinical_metadata()),
        ("Manufacturing Quality", "batches", get_manufacturing_model().get_metadata()),
        ("Pharmacovigilance", "safety_reports", get_pharmacovigilance_metadata()),
        ("Supply Chain", "inventory", get_supply_chain_metadata()),
    ]
    modules = []
    for name, table, meta in specs:
        total = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        confirmed = db.execute(f"SELECT COUNT(*) FROM {table} WHERE review_status = 'Confirmed'").fetchone()[0]
        rejected = db.execute(f"SELECT COUNT(*) FROM {table} WHERE review_status = 'Rejected'").fetchone()[0]
        pending = db.execute(f"SELECT COUNT(*) FROM {table} WHERE review_status = 'Pending'").fetchone()[0]
        modules.append(
            {
                "name": name,
                "table": table,
                "algorithm": meta["algorithm"],
                "training_data": meta["training_data"],
                "total_records": total,
                "confirmed": confirmed,
                "rejected": rejected,
                "pending": pending,
                "status": "Operational",
            }
        )
    return modules


@admin_bp.route("/admin")
@admin_required
def admin_panel():
    """Render the Admin Control Center."""
    db = get_db()
    users = [
        dict(r)
        for r in db.execute(
            "SELECT id, username, full_name, email, role, is_active, created_at FROM users ORDER BY id ASC"
        ).fetchall()
    ]
    logs = [dict(r) for r in db.execute("SELECT * FROM activity_log ORDER BY id DESC LIMIT 100").fetchall()]
    monitor = _build_monitor_payload(db)
    return render_template(
        "admin.html",
        users=users,
        logs=logs,
        monitor=monitor,
        datasets=list(ALLOWED_DATASETS.keys()),
        active_page="admin",
    )


@admin_bp.route("/api/admin/users", methods=["GET", "POST"])
@admin_required
def api_admin_users():
    db = get_db()
    if request.method == "GET":
        users = [
            dict(r)
            for r in db.execute(
                "SELECT id, username, full_name, email, role, is_active, created_at FROM users ORDER BY id ASC"
            ).fetchall()
        ]
        return jsonify({"users": users})

    payload = request.get_json(silent=True) or {}
    try:
        username = require_non_empty(payload.get("username", ""), "Username", max_len=40).lower()
        full_name = require_non_empty(payload.get("full_name", ""), "Full Name", max_len=80)
        email = require_non_empty(payload.get("email", ""), "Email", max_len=120).lower()
        password = require_non_empty(payload.get("password", ""), "Password", max_len=128)
        role = require_non_empty(payload.get("role", "user"), "Role", max_len=16).lower()
        if role not in ("admin", "user"):
            raise ValueError("Role must be 'admin' or 'user'.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters.")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    now = utc_now_iso()
    try:
        cur = db.execute(
            """
            INSERT INTO users (username, full_name, email, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            """,
            (username, full_name, email, hash_password(password), role, now),
        )
        new_id = cur.lastrowid
    except sqlite3.IntegrityError:
        return jsonify({"error": "Username or email already exists."}), 409

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Admin Panel",
        action="CREATE_USER",
        entity_type="user",
        entity_id=username,
        details=f"Admin created user '{username}' with role '{role}'.",
    )
    user = dict(
        db.execute(
            "SELECT id, username, full_name, email, role, is_active, created_at FROM users WHERE id = ?",
            (new_id,),
        ).fetchone()
    )
    return jsonify({"status": "ok", "user": user}), 201


@admin_bp.route("/api/admin/users/<int:user_id>", methods=["PATCH", "DELETE"])
@admin_required
def api_admin_user_detail(user_id: int):
    db = get_db()
    target = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if target is None:
        return jsonify({"error": "User not found."}), 404

    if request.method == "DELETE":
        if target["id"] == session.get("user_id"):
            return jsonify({"error": "You cannot delete your own active admin account."}), 400
        db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        log_activity(
            db,
            username=session["username"],
            user_role=session["role"],
            module="Admin Panel",
            action="DELETE_USER",
            entity_type="user",
            entity_id=target["username"],
            details=f"Admin deleted user '{target['username']}'.",
        )
        return jsonify({"status": "ok"})

    payload = request.get_json(silent=True) or {}
    new_role = payload.get("role", target["role"])
    if new_role not in ("admin", "user"):
        return jsonify({"error": "Role must be 'admin' or 'user'."}), 400

    new_active = int(bool(payload.get("is_active", target["is_active"])))
    if target["id"] == session.get("user_id") and (new_role != "admin" or new_active == 0):
        return jsonify({"error": "Cannot demote or deactivate your own active admin account."}), 400

    db.execute(
        "UPDATE users SET role = ?, is_active = ? WHERE id = ?",
        (new_role, new_active, user_id),
    )
    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Admin Panel",
        action="UPDATE_USER",
        entity_type="user",
        entity_id=target["username"],
        details=f"Updated '{target['username']}': role={new_role}, active={bool(new_active)}.",
    )
    updated = dict(
        db.execute(
            "SELECT id, username, full_name, email, role, is_active, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    )
    return jsonify({"status": "ok", "user": updated})


@admin_bp.route("/api/admin/datasets/<dataset_name>")
@admin_required
def api_admin_dataset(dataset_name: str):
    if dataset_name not in ALLOWED_DATASETS:
        return jsonify({"error": f"Unknown dataset '{dataset_name}'."}), 404
    db = get_db()
    rows = [dict(r) for r in db.execute(ALLOWED_DATASETS[dataset_name]).fetchall()]
    return jsonify({"dataset": dataset_name, "count": len(rows), "rows": rows})


@admin_bp.route("/api/admin/activity-logs")
@admin_required
def api_admin_logs():
    db = get_db()
    module_filter = request.args.get("module", "").strip()
    if module_filter and module_filter != "All":
        rows = [
            dict(r)
            for r in db.execute(
                "SELECT * FROM activity_log WHERE module = ? ORDER BY id DESC LIMIT 200",
                (module_filter,),
            ).fetchall()
        ]
    else:
        rows = [dict(r) for r in db.execute("SELECT * FROM activity_log ORDER BY id DESC LIMIT 200").fetchall()]
    return jsonify({"logs": rows})


@admin_bp.route("/api/admin/monitor")
@admin_required
def api_admin_monitor():
    db = get_db()
    return jsonify({"modules": _build_monitor_payload(db)})


@admin_bp.route("/api/admin/reset-demo-data", methods=["POST"])
@admin_required
def api_admin_reset_demo():
    db = get_db()
    counts = seed_database(db, force_reset_demo_data=True)
    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Admin Panel",
        action="RESET_DEMO_DATA",
        entity_type="database",
        entity_id="ALL",
        details=f"Admin reset synthetic demo datasets: {counts}.",
    )
    return jsonify({"status": "ok", "counts": counts})
