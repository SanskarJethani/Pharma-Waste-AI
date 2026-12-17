# Database Documentation — PHARMA WASTE AI

The application uses **SQLite** stored at `data/pharma_waste_ai.db` with `PRAGMA foreign_keys = ON`.

## Tables Overview

### 1. `users`
Stores authenticated user accounts and RBAC roles.
- `id` (INTEGER PK), `username` (TEXT UNIQUE), `full_name` (TEXT), `email` (TEXT UNIQUE), `password_hash` (TEXT), `role` (`'admin'` | `'user'`), `is_active` (INTEGER), `created_at` (TEXT).

### 2. `compounds` (Drug Discovery)
Stores synthetic molecular descriptors, ML predictions, and review state.
- `id` (INTEGER PK), `compound_code` (TEXT UNIQUE), `name`, `target_pathway`
- Descriptors: `molecular_weight`, `logp`, `solubility_mg_ml`, `h_bond_donors`, `h_bond_acceptors`, `tpsa`
- ML Output: `predicted_activity` (`'High'` | `'Medium'` | `'Low'`), `prediction_score` (REAL), `model_explanation` (TEXT)
- Review: `review_status` (`'Pending'` | `'Confirmed'` | `'Rejected'`), `reviewed_by`, `review_note`, `created_at`

### 3. `trial_criteria` (Clinical Trial Protocols)
Stores deterministic eligibility thresholds for synthetic clinical trial protocols.
- `id` (INTEGER PK), `trial_code` (TEXT UNIQUE), `title`, `target_condition`
- Thresholds: `min_age`, `max_age`, `min_egfr`, `max_hba1c`, `max_alt`, `min_platelets`, `max_bmi`
- Metadata: `is_active`, `created_at`

### 4. `sample_patients` (Synthetic Clinical Trial Candidates)
Stores 100% synthetic patient records (`SYN-PAT-*`) and rule-based match explanations.
- `id` (INTEGER PK), `patient_code` (TEXT UNIQUE), `age`, `gender`, `condition`
- Synthetic Labs: `egfr`, `hba1c`, `alt`, `platelets`, `bmi`
- Match Output: `matched_trial_code`, `match_status` (`'Eligible'` | `'Partial Match'` | `'Ineligible'`), `match_score`, `match_reasons` (JSON)
- Review: `review_status`, `reviewed_by`, `review_note`, `created_at`

### 5. `batches` (Manufacturing Quality Telemetry)
Stores simulated GMP batch sensor readings and anomaly detection outputs.
- `id` (INTEGER PK), `batch_code` (TEXT UNIQUE), `product_name`, `facility_line`
- Sensors: `temperature_c`, `pressure_kpa`, `humidity_pct`, `ph_level`
- Anomaly Output: `anomaly_score` (REAL), `quality_status` (`'Normal'` | `'Alert'`), `warning_message` (TEXT), `recorded_at`
- Review: `review_status`, `reviewed_by`, `review_note`

### 6. `safety_reports` (Pharmacovigilance Narratives)
Stores synthetic adverse event texts and extracted safety entities.
- `id` (INTEGER PK), `report_code` (TEXT UNIQUE), `reporter_type`, `report_text`
- NLP Extraction: `extracted_drug`, `extracted_reaction`, `extracted_timing`, `severity_level` (`'High'` | `'Moderate'` | `'Low'`), `flagged_for_review` (INTEGER), `extraction_explanation`
- Review: `review_status`, `reviewed_by`, `review_note`, `created_at`

### 7. `inventory` (Supply Chain Stock & Forecasts)
Stores regional medicine inventory, forecasted demand, and reorder quantities.
- `id` (INTEGER PK), `sku_code` (TEXT UNIQUE), `medicine_name`, `category`, `region`
- Stock & Forecast: `current_stock`, `safety_stock`, `unit_cost_usd`, `lead_time_days`, `forecasted_demand_30d`, `suggested_reorder_qty`, `stock_status` (`'Healthy'` | `'Low Stock'` | `'Critical'`), `forecast_explanation`
- Review: `review_status`, `reviewed_by`, `review_note`, `updated_at`

### 8. `sales_history` (Supporting Time-Series Table)
Stores 12-month synthetic monthly sales counts per `sku_code` and `region` used to train the Ridge demand forecasting model.
- `id` (INTEGER PK), `sku_code`, `region`, `month_index` (1–12), `month_label`, `units_sold`

### 9. `activity_log` (Human Review & Audit Trail)
Immutable ledger recording logins, logouts, ML runs, admin edits, and all `Confirm`/`Reject` decisions.
- `id` (INTEGER PK), `username`, `user_role`, `module`, `action`, `entity_type`, `entity_id`, `decision`, `details`, `created_at`
