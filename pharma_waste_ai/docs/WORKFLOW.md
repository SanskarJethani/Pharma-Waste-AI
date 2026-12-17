# Project Workflow — PHARMA WASTE AI

## 1. Startup & Initialization Workflow
1. When `app.py` starts (or `python init_db.py` runs), `database.schema.create_tables()` ensures all SQLite tables exist.
2. `database.seed.seed_database()` checks if tables are empty and populates synthetic datasets by executing the real ML and rule-based engines on synthetic records.
3. Three demo accounts (`admin`, `analyst`, `reviewer`) are created with PBKDF2-SHA256 password hashes.

## 2. Authentication & Session Workflow
1. Unauthenticated visitors are redirected to `/login` (or receive `401` on `/api/*`).
2. Successful sign-in writes a `LOGIN` entry to `activity_log` and routes the user to `/dashboard`.
3. Role checks enforce that normal `user` accounts can operate all 5 modules and Human Review actions, while `/admin` and `/api/admin/*` are restricted strictly to `admin`.

## 3. Module Execution & Human-in-the-Loop Workflow
Across every module:
1. **Input**: User submits synthetic parameters (new compound descriptors, synthetic patient labs, sensor telemetry, adverse event narrative, or SKU stock/horizon).
2. **Validation**: `utils/validators.py` checks data types and domain bounds, returning clear HTTP `400` errors on invalid data.
3. **Inference / Evaluation**: The backend runs either a Scikit-learn model or an explicitly labeled transparent rule-based engine and generates a human-readable explanation.
4. **Persistence**: The record is saved to SQLite with `review_status = 'Pending'`, and an event is logged in `activity_log`.
5. **Human Review**: A reviewer clicks **Confirm** or **Reject**, optionally adds a justification note, and `/api/review` updates the record and appends a `HUMAN_REVIEW` audit entry.

## 4. Administrative Governance Workflow
1. Administrators monitor module health and review completion rates in `/admin`.
2. Admins can create/enable/disable/promote/delete users, browse raw SQLite tables, filter the `activity_log`, or reset synthetic demo datasets cleanly.
