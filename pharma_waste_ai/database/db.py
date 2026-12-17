"""SQLite connection and helper utilities."""

import sqlite3
from pathlib import Path
from flask import current_app, g


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with row dictionary access and foreign keys enabled."""
    path = db_path or current_app.config["DATABASE"]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> sqlite3.Connection:
    """Get or create a per-request SQLite database connection."""
    if "db" not in g:
        g.db = get_connection()
    return g.db


def close_db(exception=None) -> None:
    """Close the per-request SQLite database connection if open."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app_db(app) -> None:
    """Register database teardown hook with the Flask app."""
    app.teardown_appcontext(close_db)
