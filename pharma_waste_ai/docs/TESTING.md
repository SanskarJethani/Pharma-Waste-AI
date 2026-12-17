# Testing Documentation — PHARMA WASTE AI

## Test Strategy
Verification covers two complementary levels:
1. **Automated Backend & ML Integration Tests (`tests/test_app.py`)** executed via `pytest` against an isolated temporary SQLite database.
2. **Live Application & UI Verification** running the Flask server locally and verifying HTTP responses, session workflows, charts, forms, and buttons.

## Automated Test Coverage (`tests/test_app.py`)
- **Database Initialization & Seeding:** Verifies all 9 SQLite tables exist and synthetic records are populated cleanly.
- **Authentication & RBAC:**
  - Unauthenticated access to `/dashboard` redirects to `/login`; `/api/*` returns `401`.
  - Invalid credentials return `401`.
  - Normal `user` (`analyst`) can access all 5 modules and perform Human Review, but receives `403` on `/admin` and `/api/admin/*`.
  - `admin` user can access `/admin`, create/update/delete users, browse datasets, view logs, and reset demo data.
- **Module Functional & Validation Tests:**
  - Drug Discovery: Predicts `High`/`Medium`/`Low` activity, validates numeric ranges (`400` on invalid input), persists ranked compound.
  - Clinical Trials: Matches synthetic patient with deterministic reasons, builds custom protocol criteria, re-matches cohort.
  - Manufacturing Quality: Distinguishes `Normal` telemetry vs extreme excursion `Alert` with warning details.
  - Pharmacovigilance: Extracts drug, reaction, timing, and severity tier (`High` for anaphylaxis/angioedema) and flags report.
  - Supply Chain: Forecasts demand via Ridge regression, computes reorder quantity, filters by region.
- **Human Review & Audit Trail:**
  - `Confirm` and `Reject` actions via `/api/review` update record status and append `HUMAN_REVIEW` rows to `activity_log`.

## Running the Automated Test Suite
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
