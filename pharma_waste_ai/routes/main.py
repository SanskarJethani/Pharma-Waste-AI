"""Main dashboard routes and universal human-review API endpoint."""

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from database.db import get_db
from services.review_service import apply_human_review
from utils.auth import login_required
from utils.validators import parse_int, require_non_empty

main_bp = Blueprint("main", __name__)


def _build_dashboard_summary(db) -> dict:
    """Compute live summary KPIs and chart series across all 5 modules."""
    compounds_total = db.execute("SELECT COUNT(*) FROM compounds").fetchone()[0]
    compounds_high = db.execute("SELECT COUNT(*) FROM compounds WHERE predicted_activity = 'High'").fetchone()[0]
    compounds_med = db.execute("SELECT COUNT(*) FROM compounds WHERE predicted_activity = 'Medium'").fetchone()[0]
    compounds_low = db.execute("SELECT COUNT(*) FROM compounds WHERE predicted_activity = 'Low'").fetchone()[0]

    patients_total = db.execute("SELECT COUNT(*) FROM sample_patients").fetchone()[0]
    patients_eligible = db.execute("SELECT COUNT(*) FROM sample_patients WHERE match_status = 'Eligible'").fetchone()[0]
    patients_partial = db.execute("SELECT COUNT(*) FROM sample_patients WHERE match_status = 'Partial Match'").fetchone()[0]
    patients_ineligible = db.execute("SELECT COUNT(*) FROM sample_patients WHERE match_status = 'Ineligible'").fetchone()[0]

    batches_total = db.execute("SELECT COUNT(*) FROM batches").fetchone()[0]
    batches_alert = db.execute("SELECT COUNT(*) FROM batches WHERE quality_status = 'Alert'").fetchone()[0]
    batches_normal = batches_total - batches_alert

    reports_total = db.execute("SELECT COUNT(*) FROM safety_reports").fetchone()[0]
    reports_high = db.execute("SELECT COUNT(*) FROM safety_reports WHERE severity_level = 'High'").fetchone()[0]
    reports_mod = db.execute("SELECT COUNT(*) FROM safety_reports WHERE severity_level = 'Moderate'").fetchone()[0]
    reports_low = db.execute("SELECT COUNT(*) FROM safety_reports WHERE severity_level = 'Low'").fetchone()[0]

    inventory_total = db.execute("SELECT COUNT(*) FROM inventory").fetchone()[0]
    inventory_alerts = db.execute(
        "SELECT COUNT(*) FROM inventory WHERE stock_status IN ('Low Stock', 'Critical')"
    ).fetchone()[0]

    review_counts = {"Pending": 0, "Confirmed": 0, "Rejected": 0}
    for tbl in ("compounds", "sample_patients", "batches", "safety_reports", "inventory"):
        rows = db.execute(f"SELECT review_status, COUNT(*) AS cnt FROM {tbl} GROUP BY review_status").fetchall()
        for row in rows:
            review_counts[row["review_status"]] = review_counts.get(row["review_status"], 0) + row["cnt"]

    recent_logs = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM activity_log ORDER BY id DESC LIMIT 8"
        ).fetchall()
    ]

    inventory_rows = [
        dict(r)
        for r in db.execute(
            "SELECT sku_code, medicine_name, current_stock, forecasted_demand_30d, stock_status FROM inventory ORDER BY id ASC"
        ).fetchall()
    ]

    return {
        "kpis": {
            "compounds_total": compounds_total,
            "compounds_high": compounds_high,
            "patients_total": patients_total,
            "patients_eligible": patients_eligible,
            "batches_total": batches_total,
            "batches_alert": batches_alert,
            "reports_total": reports_total,
            "reports_high": reports_high,
            "inventory_total": inventory_total,
            "inventory_alerts": inventory_alerts,
            "pending_reviews": review_counts["Pending"],
            "confirmed_reviews": review_counts["Confirmed"],
            "rejected_reviews": review_counts["Rejected"],
        },
        "charts": {
            "drug_activity": [compounds_high, compounds_med, compounds_low],
            "trial_eligibility": [patients_eligible, patients_partial, patients_ineligible],
            "batch_quality": [batches_normal, batches_alert],
            "pv_severity": [reports_high, reports_mod, reports_low],
            "review_status": [
                review_counts["Confirmed"],
                review_counts["Pending"],
                review_counts["Rejected"],
            ],
            "supply_labels": [r["medicine_name"] for r in inventory_rows],
            "supply_stock": [r["current_stock"] for r in inventory_rows],
            "supply_forecast": [r["forecasted_demand_30d"] for r in inventory_rows],
        },
        "recent_logs": recent_logs,
    }


@main_bp.route("/")
def index():
    """Redirect root requests to dashboard or login."""
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    """Render the main pharmaceutical AI executive dashboard."""
    db = get_db()
    summary = _build_dashboard_summary(db)
    return render_template("dashboard.html", summary=summary, active_page="dashboard")


@main_bp.route("/api/dashboard/summary")
@login_required
def api_dashboard_summary():
    """Return live JSON summary metrics and chart datasets for the dashboard."""
    db = get_db()
    return jsonify(_build_dashboard_summary(db))


@main_bp.route("/api/review", methods=["POST"])
@login_required
def api_human_review():
    """Apply Confirm or Reject human review to any AI module record."""
    payload = request.get_json(silent=True) or {}
    try:
        entity_type = require_non_empty(payload.get("entity_type", ""), "entity_type", max_len=40)
        record_id = parse_int(payload.get("record_id"), "record_id", min_val=1)
        decision = require_non_empty(payload.get("decision", ""), "decision", max_len=20)
        note = str(payload.get("note", "") or "").strip()[:500]
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    db = get_db()
    try:
        result = apply_human_review(
            db,
            entity_type=entity_type,
            record_id=record_id,
            decision=decision,
            reviewer_username=session["username"],
            reviewer_role=session["role"],
            note=note,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify({"status": "ok", "review": result})
