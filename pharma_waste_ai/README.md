# PHARMA WASTE AI – AI in the Pharmaceutical Industry

**BCA Major Project** — A full-stack, modular healthcare analytics SaaS demonstration platform built with **Python Flask**, **SQLite**, **Pandas**, **NumPy**, **Scikit-learn**, **Chart.js**, and a responsive **Purple, White & Gold** dashboard UI.

> **Educational & Ethical Disclaimer:** All datasets in this application are **100% synthetic**. Predictions, eligibility matches, anomaly alerts, safety extractions, and demand forecasts are for academic demonstration only. They are **not clinically validated** and do **not** provide medical diagnosis, treatment advice, or regulatory safety determinations.

---

## Core Modules & Methods

| Module | Method / Algorithm | Honest Classification | Purpose |
| :--- | :--- | :--- | :--- |
| **1. Drug Discovery** | Scikit-learn `RandomForestClassifier` | Machine Learning | Predicts `High` / `Medium` / `Low` activity from synthetic molecular descriptors and ranks leads |
| **2. Clinical Trials** | Deterministic Threshold Evaluator | Rule-Based Logic (Not ML) | Matches synthetic patients (`SYN-PAT-*`) against age, condition, and lab criteria with explicit pass/fail reasons |
| **3. Manufacturing Quality** | Scikit-learn `IsolationForest` + GMP Bands | Machine Learning + Rules | Detects anomalous temperature, pressure, humidity, and pH readings (`Normal` vs `Alert`) |
| **4. Pharmacovigilance** | Regex + Domain Lexicon Pipeline | Rule-Based NLP (Not ML) | Extracts drug name, adverse reaction, onset timing, and severity tier from synthetic reports |
| **5. Supply Chain** | Scikit-learn `Ridge` Regression | Machine Learning | Forecasts 30/60/90-day demand using trend + Fourier seasonality and computes reorder quantities |

Every AI-generated or rule-evaluated output supports **Human-in-the-Loop Review** (`Confirm` / `Reject` with reviewer notes) stored in SQLite's `activity_log`.

---

## Project Structure

```text
pharma_waste_ai/
├── app.py                     # Flask application factory & entry point
├── config.py                  # Configuration & demo disclaimer
├── init_db.py                 # Standalone SQLite schema + synthetic seeder CLI
├── requirements.txt           # Python dependencies
├── database/
│   ├── db.py                  # SQLite connection lifecycle
│   ├── schema.py              # DDL for all 8+1 SQLite tables
│   └── seed.py                # Synthetic dataset generator
├── ml_models/
│   ├── drug_discovery.py      # RandomForest SAR classifier
│   ├── clinical_trials.py     # Deterministic rule-based trial matcher
│   ├── manufacturing_quality.py # IsolationForest anomaly detector
│   ├── pharmacovigilance.py   # Transparent regex + lexicon NLP extractor
│   └── supply_chain.py        # Ridge trend + seasonal demand forecaster
├── routes/
│   ├── auth.py                # Login / logout & session management
│   ├── main.py                # Executive dashboard & /api/review
│   ├── modules.py             # Endpoints for all 5 domain modules
│   └── admin.py               # Admin-only user, dataset & audit routes
├── services/
│   └── review_service.py      # Centralized Confirm/Reject audit service
├── utils/
│   ├── auth.py                # PBKDF2-SHA256 hashing & RBAC decorators
│   ├── validators.py          # Numeric/string input validators
│   └── audit.py               # Activity log writer
├── static/
│   ├── css/style.css          # Purple, white & gold SaaS stylesheet
│   └── js/main.js             # API client, review modal & toast helpers
├── templates/                 # Jinja2 HTML5 templates + Chart.js
├── docs/                      # Architecture, DB, Workflow, Modules & Testing docs
└── tests/
    └── test_app.py            # Automated pytest verification suite
```

---

## Installation & Running Locally

### 1. Create and Activate Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Initialize Database & Synthetic Datasets
```powershell
python init_db.py
```
*(Optional: run `python init_db.py --reset` to reset synthetic datasets back to defaults.)*

### 4. Start the Flask Server
```powershell
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

---

## Demo Login Credentials

| Role | Username | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `Admin@123` | Full access to all 5 modules, Human Review, and **Admin Panel** |
| **User** | `analyst` | `User@123` | Access to Dashboard, all 5 modules, and Human Review (`403` on Admin Panel) |
| **User** | `reviewer` | `User@123` | Access to Dashboard, all 5 modules, and Human Review (`403` on Admin Panel) |

---

## Documentation Index

- [System Architecture](docs/ARCHITECTURE.md)
- [Database Documentation](docs/DATABASE.md)
- [Project Workflow](docs/WORKFLOW.md)
- [Module Descriptions](docs/MODULES.md)
- [Testing Documentation](docs/TESTING.md)
