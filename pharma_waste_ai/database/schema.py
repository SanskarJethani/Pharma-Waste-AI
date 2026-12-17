"""SQLite schema definition for all Pharma Waste AI tables."""

import sqlite3


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'user')) DEFAULT 'user',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS compounds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    compound_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    target_pathway TEXT NOT NULL,
    molecular_weight REAL NOT NULL,
    logp REAL NOT NULL,
    solubility_mg_ml REAL NOT NULL,
    h_bond_donors INTEGER NOT NULL,
    h_bond_acceptors INTEGER NOT NULL,
    tpsa REAL NOT NULL,
    predicted_activity TEXT NOT NULL CHECK(predicted_activity IN ('High', 'Medium', 'Low')),
    prediction_score REAL NOT NULL,
    model_explanation TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK(review_status IN ('Pending', 'Confirmed', 'Rejected')) DEFAULT 'Pending',
    reviewed_by TEXT,
    review_note TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trial_criteria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trial_code TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    target_condition TEXT NOT NULL,
    min_age INTEGER NOT NULL,
    max_age INTEGER NOT NULL,
    min_egfr REAL NOT NULL,
    max_hba1c REAL NOT NULL,
    max_alt REAL NOT NULL,
    min_platelets REAL NOT NULL,
    max_bmi REAL NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sample_patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_code TEXT UNIQUE NOT NULL,
    age INTEGER NOT NULL,
    gender TEXT NOT NULL,
    condition TEXT NOT NULL,
    egfr REAL NOT NULL,
    hba1c REAL NOT NULL,
    alt REAL NOT NULL,
    platelets REAL NOT NULL,
    bmi REAL NOT NULL,
    matched_trial_code TEXT,
    match_status TEXT NOT NULL CHECK(match_status IN ('Eligible', 'Partial Match', 'Ineligible')),
    match_score REAL NOT NULL,
    match_reasons TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK(review_status IN ('Pending', 'Confirmed', 'Rejected')) DEFAULT 'Pending',
    reviewed_by TEXT,
    review_note TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_code TEXT UNIQUE NOT NULL,
    product_name TEXT NOT NULL,
    facility_line TEXT NOT NULL,
    temperature_c REAL NOT NULL,
    pressure_kpa REAL NOT NULL,
    humidity_pct REAL NOT NULL,
    ph_level REAL NOT NULL,
    anomaly_score REAL NOT NULL,
    quality_status TEXT NOT NULL CHECK(quality_status IN ('Normal', 'Alert')),
    warning_message TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK(review_status IN ('Pending', 'Confirmed', 'Rejected')) DEFAULT 'Pending',
    reviewed_by TEXT,
    review_note TEXT
);

CREATE TABLE IF NOT EXISTS safety_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_code TEXT UNIQUE NOT NULL,
    reporter_type TEXT NOT NULL,
    report_text TEXT NOT NULL,
    extracted_drug TEXT NOT NULL,
    extracted_reaction TEXT NOT NULL,
    extracted_timing TEXT NOT NULL,
    severity_level TEXT NOT NULL CHECK(severity_level IN ('High', 'Moderate', 'Low')),
    flagged_for_review INTEGER NOT NULL DEFAULT 1,
    extraction_explanation TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK(review_status IN ('Pending', 'Confirmed', 'Rejected')) DEFAULT 'Pending',
    reviewed_by TEXT,
    review_note TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku_code TEXT UNIQUE NOT NULL,
    medicine_name TEXT NOT NULL,
    category TEXT NOT NULL,
    region TEXT NOT NULL,
    current_stock INTEGER NOT NULL,
    safety_stock INTEGER NOT NULL,
    unit_cost_usd REAL NOT NULL,
    lead_time_days INTEGER NOT NULL,
    forecasted_demand_30d INTEGER NOT NULL,
    suggested_reorder_qty INTEGER NOT NULL,
    stock_status TEXT NOT NULL CHECK(stock_status IN ('Healthy', 'Low Stock', 'Critical')),
    forecast_explanation TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK(review_status IN ('Pending', 'Confirmed', 'Rejected')) DEFAULT 'Pending',
    reviewed_by TEXT,
    review_note TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sales_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku_code TEXT NOT NULL,
    region TEXT NOT NULL,
    month_index INTEGER NOT NULL,
    month_label TEXT NOT NULL,
    units_sold INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    user_role TEXT NOT NULL,
    module TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    decision TEXT,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def create_tables(conn: sqlite3.Connection) -> None:
    """Create all application tables if they do not already exist."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()
