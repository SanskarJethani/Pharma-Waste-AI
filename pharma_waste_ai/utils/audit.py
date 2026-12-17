"""Activity logging helper for human review decisions and system events."""

from datetime import datetime, timezone
import sqlite3


def utc_now_iso() -> str:
    """Return current UTC timestamp formatted cleanly for display and sorting."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def log_activity(
    conn: sqlite3.Connection,
    *,
    username: str,
    user_role: str,
    module: str,
    action: str,
    entity_type: str,
    entity_id: str,
    details: str,
    decision: str | None = None,
) -> None:
    """Insert an immutable audit record into activity_log."""
    conn.execute(
        """
        INSERT INTO activity_log (
            username, user_role, module, action, entity_type, entity_id, decision, details, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            username,
            user_role,
            module,
            action,
            entity_type,
            str(entity_id),
            decision,
            details,
            utc_now_iso(),
        ),
    )
    conn.commit()
