# Module Descriptions — PHARMA WASTE AI

## 1. Drug Discovery (`ml_models/drug_discovery.py`)
- **Technique:** Scikit-learn `RandomForestClassifier` (120 estimators, `max_depth=7`, `random_state=42`).
- **Inputs:** Compound Name, Target Pathway, Molecular Weight (Da), LogP, Solubility (mg/mL), H-Bond Donors, H-Bond Acceptors, TPSA (Å²).
- **Outputs:** Predicted Activity (`High`, `Medium`, `Low`), weighted probability ranking score (`0.0–1.0`), and feature-importance explanation.
- **UI Features:** Interactive compound screening form, feature-importance Chart.js horizontal bar chart, ranked table, Confirm/Reject review.

## 2. Clinical Trials (`ml_models/clinical_trials.py`)
- **Technique:** **Deterministic Rule-Based Protocol Criteria Matcher** *(explicitly labeled as rule-based logic, not ML)*.
- **Inputs:** Protocol selection, synthetic patient age, gender, condition, eGFR, HbA1c, ALT, platelet count, and BMI.
- **Outputs:** `Eligible`, `Partial Match`, or `Ineligible`, percentage match score, and per-criterion pass/fail badges.
- **UI Features:** Synthetic patient evaluation form, one-click batch re-matching across all synthetic patients, custom protocol criteria builder, Confirm/Reject review.

## 3. Manufacturing Quality (`ml_models/manufacturing_quality.py`)
- **Technique:** Scikit-learn `IsolationForest` trained on 300 nominal synthetic cleanroom/bioreactor vectors, paired with GMP band threshold diagnostics.
- **Inputs:** Product Name, Facility Line, Temperature (°C), Pressure (kPa), Humidity (%), pH Level.
- **Outputs:** Anomaly Score (`0.01–0.99`), `Normal` or `Alert` status, and explicit excursion warning messages.
- **UI Features:** Preset Normal / Preset Excursion test buttons, Chart.js telemetry trend line, batch table, Confirm/Reject review.

## 4. Pharmacovigilance (`ml_models/pharmacovigilance.py`)
- **Technique:** **Transparent Regex & Domain Lexicon NLP Pipeline** *(explicitly labeled as rule-based text processing, not black-box ML)*.
- **Inputs:** Reporter source and synthetic adverse event narrative text.
- **Outputs:** Extracted Drug Name, Extracted Adverse Reaction(s), Extracted Onset Timing, Severity (`High`, `Moderate`, `Low`), `flagged_for_review` flag, and rule trace.
- **UI Features:** Sample narrative quick-fill buttons, Chart.js severity distribution chart, flagged report queue, Confirm/Reject review.

## 5. Supply Chain (`ml_models/supply_chain.py`)
- **Technique:** Scikit-learn `Ridge` regression with linear time trend + Fourier annual seasonality (`sin`/`cos`) trained on 12-month synthetic sales series per SKU.
- **Inputs:** SKU selection, forecast horizon (1–3 months), current regional stock, safety stock target.
- **Outputs:** Forecasted demand, Suggested Reorder Quantity (`max(0, Forecast + Safety - Current)`), Stock Status (`Healthy`, `Low Stock`, `Critical`), and trend explanation.
- **UI Features:** Low-stock alert banner, 12-month sales history Chart.js plot, region filter, Confirm/Reject review.
