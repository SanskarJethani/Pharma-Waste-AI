"""Centralized Human Review service (Confirm / Reject) across all AI modules."""

from __future__ import annotations

import sqlite3
from utils.audit import log_activity

ENTITY_CONFIG = {
    "compound": {
        "table": "compounds",
        "code_col": "compound_code",
        "module": "Drug Discovery",
    },
    "sample_patient": {
        "table": "sample_patients",
        "code_col": "patient_code",
        "module": "Clinical Trials",
    },
    "batch": {
        "table": "batches",
        "code_col": "batch_code",
        "module": "Manufacturing Quality",
    },
    "safety_report": {
        "table": "safety_reports",
        "code_col": "report_code",
        "module": "Pharmacovigilance",
    },
    "inventory": {
        "table": "inventory",
        "code_col": "sku_code",
        "module": "Supply Chain",
    },
}


def apply_human_review(
    conn: sqlite3.Connection,
    *,
    entity_type: str,
    record_id: int,
    decision: str,
    reviewer_username: str,
    reviewer_role: str,
    note: str = "",
) -> dict:
    """Persist a Confirm or Reject decision and append an activity log entry."""
    if entity_type not in ENTITY_CONFIG:
        raise ValueError(f"Unsupported entity_type '{entity_type}'.")
    if decision not in ("Confirmed", "Rejected"):
        raise ValueError("Decision must be 'Confirmed' or 'Rejected'.")

    cfg = ENTITY_CONFIG[entity_type]
    table = cfg["table"]
    code_col = cfg["code_col"]

    row = conn.execute(f"SELECT id, {code_col} AS code FROM {table} WHERE id = ?", (record_id,)).fetchone()
    if row is None:
        raise LookupError(f"Record #{record_id} not found in {table}.")

    clean_note = note.strip() or f"{decision} by {reviewer_username}"
    conn.execute(
        f"""
        UPDATE {table}
        SET review_status = ?, reviewed_by = ?, review_note = ?
        WHERE id = ?
        """,
        (decision, reviewer_username, clean_note, record_id),
    )

    log_activity(
        conn,
        username=reviewer_username,
        user_role=reviewer_role,
        module=cfg["module"],
        action="HUMAN_REVIEW",
        entity_type=entity_type,
        entity_id=row["code"],
        decision=decision,
        details=clean_note,
    )

    return {
        "entity_type": entity_type,
        "id": record_id,
        "code": row["code"],
        "review_status": decision,
        "reviewed_by": reviewer_username,
        "review_note": clean_note,
    }
