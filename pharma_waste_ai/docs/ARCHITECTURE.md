# System Architecture — PHARMA WASTE AI

## Architectural Pattern
Pharma Waste AI follows a **clean 4-layer modular Flask architecture** separating presentation, HTTP routing/validation, domain AI/analytics engines, and SQLite persistence:

1. **Presentation Layer (`templates/`, `static/`)**
   - Jinja2 HTML5 templates rendered server-side with Chart.js visualizations and vanilla JavaScript (`fetch` JSON APIs) for interactive predictions, filtering, and human-review modals.
   - Styled using a custom Purple, White & Subtle Gold CSS design system (`static/css/style.css`).

2. **Web & API Routing Layer (`routes/`)**
   - `auth.py`: Session-based authentication using PBKDF2-SHA256 (`werkzeug.security`).
   - `main.py`: Executive dashboard KPIs, Chart.js aggregates, and universal `/api/review` endpoint.
   - `modules.py`: Dedicated pages and REST-style JSON APIs for all 5 pharmaceutical modules.
   - `admin.py`: `@admin_required`-protected governance endpoints (user management, dataset inspector, audit log filter, module monitor, demo reset).

3. **Domain & AI/Analytics Layer (`ml_models/`, `services/`, `utils/`)**
   - `ml_models/` cleanly isolates Scikit-learn models (`RandomForestClassifier`, `IsolationForest`, `Ridge`) from transparent rule-based engines (`clinical_trials.py`, `pharmacovigilance.py`).
   - `services/review_service.py` centralizes `Confirm` / `Reject` state transitions and audit logging across all modules.
   - `utils/validators.py` enforces strict range and type validation on all user inputs.

4. **Persistence Layer (`database/`)**
   - `schema.py` defines 8 core tables + `sales_history` in SQLite (`data/pharma_waste_ai.db`).
   - `seed.py` populates 100% synthetic demonstration data computed dynamically through the actual AI/rule engines.

## Architecture Flow

```text
[Browser UI (HTML5/CSS3/JS + Chart.js)]
        │  HTTP / JSON (Session Cookie + RBAC)
        ▼
[Flask Blueprints (routes/)] ──▶ [Input Validators (utils/validators.py)]
        │
        ├──▶ [ML Engines (RandomForest, IsolationForest, Ridge)]
        ├──▶ [Transparent Rule Engines (Trial Matcher, PV NLP)]
        ├──▶ [Human Review Service (services/review_service.py)]
        │
        ▼
[SQLite Database (database/db.py + schema.py)]
```

## Security & Role-Based Access Control (RBAC)
- Passwords are never stored in plaintext; `generate_password_hash(..., method="pbkdf2:sha256")` hashes all credentials.
- `@login_required` protects every dashboard, module page, and API endpoint.
- `@admin_required` enforces `session["role"] == "admin"` on `/admin` and `/api/admin/*`, returning HTTP `403` for non-admin accounts.
- Session cookies set `HttpOnly=True` and `SameSite="Lax"`.
