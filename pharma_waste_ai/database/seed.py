"""Synthetic dataset generator and database seeder for Pharma Waste AI.

All data generated here is 100% synthetic for educational demonstration only.
"""

from __future__ import annotations

import sqlite3
from ml_models.clinical_trials import evaluate_patient_eligibility
from ml_models.drug_discovery import get_drug_discovery_model
from ml_models.manufacturing_quality import get_manufacturing_model
from ml_models.pharmacovigilance import analyze_adverse_event_report
from ml_models.supply_chain import forecast_medicine_demand
from utils.audit import utc_now_iso
from utils.auth import hash_password


def seed_database(conn: sqlite3.Connection, force_reset_demo_data: bool = False) -> dict:
    """Seed users and synthetic datasets across all 5 modules if tables are empty."""
    now = utc_now_iso()

    if force_reset_demo_data:
        for tbl in (
            "compounds",
            "sample_patients",
            "trial_criteria",
            "batches",
            "safety_reports",
            "inventory",
            "sales_history",
        ):
            conn.execute(f"DELETE FROM {tbl}")
        conn.commit()

    # 1. Seed Users (only if empty)
    user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        demo_users = [
            ("admin", "Dr. Elena Vance (Demo Admin)", "admin@pharmawaste.demo", "Admin@123", "admin"),
            ("analyst", "Rohan Mehta (Pharma Analyst)", "analyst@pharmawaste.demo", "User@123", "user"),
            ("reviewer", "Ananya Nair (QA Reviewer)", "reviewer@pharmawaste.demo", "User@123", "user"),
        ]
        for uname, fname, email, pwd, role in demo_users:
            conn.execute(
                """
                INSERT INTO users (username, full_name, email, password_hash, role, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (uname, fname, email, hash_password(pwd), role, now),
            )

    # 2. Seed Synthetic Compounds (Drug Discovery)
    if conn.execute("SELECT COUNT(*) FROM compounds").fetchone()[0] == 0:
        dd_model = get_drug_discovery_model()
        sample_compounds = [
            ("CMP-1001", "Vexarib-Alpha", "Kinase Inhibitor", 362.4, 2.45, 9.8, 2, 5, 78.5),
            ("CMP-1002", "Solvapram-D", "GPCR Modulator", 318.2, 2.10, 12.4, 1, 4, 64.2),
            ("CMP-1003", "Glycozen-14", "Metabolic Enzyme", 412.8, 3.05, 6.7, 3, 6, 94.0),
            ("CMP-1004", "Neuroval-X", "Ion Channel Blocker", 289.5, 2.85, 7.2, 1, 3, 52.1),
            ("CMP-1005", "Lipoblock-9", "Protease Inhibitor", 538.6, 5.15, 0.85, 5, 10, 146.3),
            ("CMP-1006", "Cardiofix-22", "Beta-Adrenergic", 341.0, 1.90, 10.5, 2, 5, 72.4),
            ("CMP-1007", "Oncostat-77", "HDAC Inhibitor", 455.3, 3.60, 3.4, 3, 7, 108.6),
            ("CMP-1008", "Hydrolyte-3", "Antiviral Polymerase", 398.1, 1.45, 8.9, 3, 6, 112.0),
            ("CMP-1009", "Macroster-B", "Macrocycle Binder", 642.9, 5.80, 0.35, 6, 11, 162.5),
            ("CMP-1010", "Azolam-Pro", "Serotonin Modulator", 274.3, 2.30, 5.6, 1, 4, 48.9),
            ("CMP-1011", "Peptilink-5", "Peptidomimetic", 590.4, 0.40, 1.9, 6, 10, 158.0),
            ("CMP-1012", "Bioquin-88", "Topoisomerase Lead", 376.5, 2.95, 6.1, 2, 5, 81.2),
        ]
        for idx, (code, name, pathway, mw, logp, sol, hbd, hba, tpsa) in enumerate(sample_compounds):
            pred = dd_model.predict_compound(
                {
                    "molecular_weight": mw,
                    "logp": logp,
                    "solubility_mg_ml": sol,
                    "h_bond_donors": hbd,
                    "h_bond_acceptors": hba,
                    "tpsa": tpsa,
                }
            )
            review_status = "Confirmed" if idx in (0, 1) else "Pending"
            reviewed_by = "admin" if review_status == "Confirmed" else None
            review_note = "Lead series prioritized for synthetic assay bench check." if review_status == "Confirmed" else None
            conn.execute(
                """
                INSERT INTO compounds (
                    compound_code, name, target_pathway, molecular_weight, logp,
                    solubility_mg_ml, h_bond_donors, h_bond_acceptors, tpsa,
                    predicted_activity, prediction_score, model_explanation,
                    review_status, reviewed_by, review_note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    code, name, pathway, mw, logp, sol, hbd, hba, tpsa,
                    pred["predicted_activity"], pred["prediction_score"], pred["model_explanation"],
                    review_status, reviewed_by, review_note, now,
                ),
            )

    # 3. Seed Trial Criteria & Synthetic Patients (Clinical Trials)
    if conn.execute("SELECT COUNT(*) FROM trial_criteria").fetchone()[0] == 0:
        criteria_rows = [
            ("TRIAL-MET-101", "GlycoBalance Phase II (Synthetic)", "Type 2 Diabetes", 25, 70, 55.0, 9.5, 55.0, 140.0, 36.0),
            ("TRIAL-ONC-204", "OncoTarget Biomarker Cohort (Synthetic)", "Solid Tumor", 21, 75, 60.0, 8.5, 45.0, 150.0, 34.0),
            ("TRIAL-CRD-302", "LipidGuard Prevention Study (Synthetic)", "Hyperlipidemia", 30, 72, 50.0, 9.0, 50.0, 130.0, 38.0),
        ]
        for row in criteria_rows:
            conn.execute(
                """
                INSERT INTO trial_criteria (
                    trial_code, title, target_condition, min_age, max_age,
                    min_egfr, max_hba1c, max_alt, min_platelets, max_bmi, is_active, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (*row, now),
            )

    if conn.execute("SELECT COUNT(*) FROM sample_patients").fetchone()[0] == 0:
        criteria_map = {
            r["trial_code"]: dict(r)
            for r in conn.execute("SELECT * FROM trial_criteria").fetchall()
        }
        synthetic_patients = [
            ("SYN-PAT-001", 48, "Female", "Type 2 Diabetes", 78.0, 7.6, 29.0, 225.0, 28.4, "TRIAL-MET-101"),
            ("SYN-PAT-002", 61, "Male", "Type 2 Diabetes", 64.0, 8.4, 38.0, 190.0, 31.2, "TRIAL-MET-101"),
            ("SYN-PAT-003", 55, "Female", "Type 2 Diabetes", 42.0, 9.8, 44.0, 175.0, 33.0, "TRIAL-MET-101"),
            ("SYN-PAT-004", 74, "Male", "Type 2 Diabetes", 58.0, 7.9, 64.0, 155.0, 29.1, "TRIAL-MET-101"),
            ("SYN-PAT-005", 44, "Female", "Solid Tumor", 86.0, 5.9, 31.0, 240.0, 24.8, "TRIAL-ONC-204"),
            ("SYN-PAT-006", 59, "Male", "Solid Tumor", 72.0, 6.4, 41.0, 185.0, 27.5, "TRIAL-ONC-204"),
            ("SYN-PAT-007", 63, "Female", "Solid Tumor", 68.0, 6.8, 52.0, 128.0, 26.2, "TRIAL-ONC-204"),
            ("SYN-PAT-008", 52, "Male", "Hyperlipidemia", 81.0, 6.1, 33.0, 210.0, 29.5, "TRIAL-CRD-302"),
            ("SYN-PAT-009", 67, "Female", "Hyperlipidemia", 63.0, 7.2, 36.0, 195.0, 32.8, "TRIAL-CRD-302"),
            ("SYN-PAT-010", 39, "Male", "Hyperlipidemia", 92.0, 5.6, 27.0, 260.0, 25.4, "TRIAL-CRD-302"),
            ("SYN-PAT-011", 28, "Female", "Asthma", 96.0, 5.3, 22.0, 250.0, 22.9, "TRIAL-MET-101"),
            ("SYN-PAT-012", 50, "Male", "Type 2 Diabetes", 71.0, 8.9, 49.0, 165.0, 35.1, "TRIAL-MET-101"),
        ]
        for idx, (pcode, age, gender, cond, egfr, hba1c, alt, plt, bmi, tcode) in enumerate(synthetic_patients):
            patient_dict = {
                "age": age, "gender": gender, "condition": cond,
                "egfr": egfr, "hba1c": hba1c, "alt": alt, "platelets": plt, "bmi": bmi,
            }
            res = evaluate_patient_eligibility(patient_dict, criteria_map[tcode])
            r_status = "Confirmed" if idx == 0 else "Pending"
            r_by = "reviewer" if r_status == "Confirmed" else None
            r_note = "Synthetic pre-screen verified against protocol thresholds." if r_status == "Confirmed" else None
            conn.execute(
                """
                INSERT INTO sample_patients (
                    patient_code, age, gender, condition, egfr, hba1c, alt, platelets, bmi,
                    matched_trial_code, match_status, match_score, match_reasons,
                    review_status, reviewed_by, review_note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pcode, age, gender, cond, egfr, hba1c, alt, plt, bmi,
                    res["matched_trial_code"], res["match_status"], res["match_score"], res["match_reasons"],
                    r_status, r_by, r_note, now,
                ),
            )

    # 4. Seed Simulated Manufacturing Batches
    if conn.execute("SELECT COUNT(*) FROM batches").fetchone()[0] == 0:
        mfg_model = get_manufacturing_model()
        sample_batches = [
            ("BATCH-2026-001", "Metformin XR 500mg", "Cleanroom Line A", 21.8, 101.4, 44.5, 7.05),
            ("BATCH-2026-002", "Atorvastatin 20mg", "Tableting Suite B", 22.3, 101.1, 46.2, 7.12),
            ("BATCH-2026-003", "Amoxicillin Oral", "Sterile Fill C1", 28.9, 105.8, 63.4, 7.85),
            ("BATCH-2026-004", "Lisinopril 10mg", "Cleanroom Line A", 21.5, 101.6, 43.0, 7.08),
            ("BATCH-2026-005", "Insulin Vial Series", "Bioreactor B2", 22.1, 100.9, 45.8, 7.15),
            ("BATCH-2026-006", "Cefuroxime Injectable", "Sterile Fill C1", 16.4, 96.2, 29.5, 6.25),
            ("BATCH-2026-007", "Omeprazole DR", "Granulation Unit D", 22.7, 101.8, 47.1, 7.02),
            ("BATCH-2026-008", "Azithromycin 250mg", "Tableting Suite B", 21.9, 101.2, 44.0, 7.10),
            ("BATCH-2026-009", "Ondansetron IV", "Bioreactor B2", 26.8, 104.9, 59.8, 7.62),
            ("BATCH-2026-010", "Amlodipine 5mg", "Cleanroom Line A", 22.0, 101.5, 45.0, 7.09),
        ]
        for idx, (bcode, prod, line, temp, press, hum, ph) in enumerate(sample_batches):
            eval_res = mfg_model.evaluate_reading(
                {"temperature_c": temp, "pressure_kpa": press, "humidity_pct": hum, "ph_level": ph}
            )
            r_status = "Confirmed" if idx == 2 else "Pending"
            r_by = "admin" if r_status == "Confirmed" else None
            r_note = "Batch placed on simulated QA hold due to HVAC excursion." if r_status == "Confirmed" else None
            conn.execute(
                """
                INSERT INTO batches (
                    batch_code, product_name, facility_line, temperature_c, pressure_kpa,
                    humidity_pct, ph_level, anomaly_score, quality_status, warning_message,
                    recorded_at, review_status, reviewed_by, review_note
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bcode, prod, line, temp, press, hum, ph,
                    eval_res["anomaly_score"], eval_res["quality_status"], eval_res["warning_message"],
                    now, r_status, r_by, r_note,
                ),
            )

    # 5. Seed Synthetic Safety Reports (Pharmacovigilance)
    if conn.execute("SELECT COUNT(*) FROM safety_reports").fetchone()[0] == 0:
        sample_reports = [
            (
                "PV-SYN-001",
                "Simulated Clinician Report",
                "Synthetic patient developed urticaria and shortness of breath within 25 minutes after first dose of Amoxicillin 500 mg.",
            ),
            (
                "PV-SYN-002",
                "Simulated Patient Portal",
                "Reported mild nausea and headache about 2 hours after taking Metformin 500 mg tablet.",
            ),
            (
                "PV-SYN-003",
                "Simulated Hospital Audit",
                "Synthetic case noted myalgia and elevated liver enzymes on day 14 of Atorvastatin 40 mg therapy.",
            ),
            (
                "PV-SYN-004",
                "Simulated Pharmacy Log",
                "Experienced dizziness and hypotension around 45 minutes after Lisinopril 10 mg administration.",
            ),
            (
                "PV-SYN-005",
                "Simulated Clinical Desk",
                "Observed angioedema and anaphylaxis immediately after Cefuroxime infusion in synthetic test narrative.",
            ),
            (
                "PV-SYN-006",
                "Simulated Patient Portal",
                "Mild fatigue and drowsiness reported after 3 days of Omeprazole 20 mg use.",
            ),
            (
                "PV-SYN-007",
                "Simulated Ward Log",
                "Skin rash and vomiting observed within 4 hours after Azithromycin 250 mg oral dose.",
            ),
        ]
        for idx, (rcode, rtype, rtext) in enumerate(sample_reports):
            nlp = analyze_adverse_event_report(rtext)
            r_status = "Confirmed" if idx == 0 else "Pending"
            r_by = "reviewer" if r_status == "Confirmed" else None
            r_note = "Escalated in demo pharmacovigilance queue." if r_status == "Confirmed" else None
            conn.execute(
                """
                INSERT INTO safety_reports (
                    report_code, reporter_type, report_text, extracted_drug,
                    extracted_reaction, extracted_timing, severity_level,
                    flagged_for_review, extraction_explanation,
                    review_status, reviewed_by, review_note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rcode, rtype, rtext, nlp["extracted_drug"],
                    nlp["extracted_reaction"], nlp["extracted_timing"], nlp["severity_level"],
                    nlp["flagged_for_review"], nlp["extraction_explanation"],
                    r_status, r_by, r_note, now,
                ),
            )

    # 6. Seed Supply Chain Inventory & 12-Month Sales History
    if conn.execute("SELECT COUNT(*) FROM inventory").fetchone()[0] == 0:
        month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        sku_configs = [
            ("SKU-MET-500", "Metformin XR 500mg", "Metabolic", "North", 920, 450, 12.50, 7, [780, 810, 845, 870, 910, 930, 960, 995, 1020, 1060, 1110, 1150]),
            ("SKU-AMX-500", "Amoxicillin 500mg", "Antibiotic", "South", 410, 500, 9.80, 5, [620, 640, 590, 560, 540, 580, 690, 760, 830, 890, 940, 980]),
            ("SKU-ATR-020", "Atorvastatin 20mg", "Cardiovascular", "West", 1680, 400, 18.20, 6, [820, 835, 850, 860, 875, 890, 910, 920, 935, 950, 965, 980]),
            ("SKU-INS-100", "Insulin Glargine Vial", "Cold-Chain Biologic", "East", 240, 350, 42.00, 10, [480, 495, 510, 525, 550, 570, 590, 610, 635, 660, 690, 720]),
            ("SKU-AZT-250", "Azithromycin 250mg", "Antibiotic", "North", 540, 320, 14.40, 5, [490, 510, 470, 450, 440, 480, 550, 610, 670, 720, 760, 790]),
            ("SKU-LIS-010", "Lisinopril 10mg", "Cardiovascular", "South", 1450, 360, 11.10, 4, [690, 705, 720, 735, 750, 760, 775, 790, 800, 815, 830, 845]),
            ("SKU-OND-004", "Ondansetron IV 4mg", "Oncology Support", "West", 190, 260, 26.50, 8, [310, 325, 340, 355, 370, 385, 400, 415, 430, 450, 470, 490]),
            ("SKU-OMP-020", "Omeprazole DR 20mg", "Gastrointestinal", "East", 1120, 300, 8.90, 4, [640, 650, 665, 670, 685, 700, 710, 725, 735, 750, 765, 780]),
        ]
        for idx, (sku, name, cat, region, stock, safety, cost, lead, hist) in enumerate(sku_configs):
            for m_idx, (m_label, units) in enumerate(zip(month_labels, hist), start=1):
                conn.execute(
                    """
                    INSERT INTO sales_history (sku_code, region, month_index, month_label, units_sold)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (sku, region, m_idx, m_label, units),
                )
            fc = forecast_medicine_demand(hist, stock, safety, horizon_months=1)
            r_status = "Confirmed" if idx == 3 else "Pending"
            r_by = "analyst" if r_status == "Confirmed" else None
            r_note = "Cold-chain replenishment PO drafted in simulation." if r_status == "Confirmed" else None
            conn.execute(
                """
                INSERT INTO inventory (
                    sku_code, medicine_name, category, region, current_stock, safety_stock,
                    unit_cost_usd, lead_time_days, forecasted_demand_30d, suggested_reorder_qty,
                    stock_status, forecast_explanation, review_status, reviewed_by, review_note, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sku, name, cat, region, stock, safety, cost, lead,
                    fc["forecasted_demand_30d"], fc["suggested_reorder_qty"],
                    fc["stock_status"], fc["forecast_explanation"],
                    r_status, r_by, r_note, now,
                ),
            )

    # 7. Seed Initial Activity Log if empty
    if conn.execute("SELECT COUNT(*) FROM activity_log").fetchone()[0] == 0:
        initial_logs = [
            ("admin", "admin", "System", "SEED_DATA", "database", "ALL", None, "Initialized Pharma Waste AI SQLite schema and synthetic datasets."),
            ("admin", "admin", "Drug Discovery", "HUMAN_REVIEW", "compound", "CMP-1001", "Confirmed", "Lead series prioritized for synthetic assay bench check."),
            ("reviewer", "user", "Clinical Trials", "HUMAN_REVIEW", "sample_patient", "SYN-PAT-001", "Confirmed", "Synthetic pre-screen verified against protocol thresholds."),
            ("admin", "admin", "Manufacturing Quality", "HUMAN_REVIEW", "batch", "BATCH-2026-003", "Confirmed", "Batch placed on simulated QA hold due to HVAC excursion."),
            ("reviewer", "user", "Pharmacovigilance", "HUMAN_REVIEW", "safety_report", "PV-SYN-001", "Confirmed", "Escalated in demo pharmacovigilance queue."),
            ("analyst", "user", "Supply Chain", "HUMAN_REVIEW", "inventory", "SKU-INS-100", "Confirmed", "Cold-chain replenishment PO drafted in simulation."),
        ]
        for uname, role, mod, act, etype, eid, dec, det in initial_logs:
            conn.execute(
                """
                INSERT INTO activity_log (
                    username, user_role, module, action, entity_type, entity_id, decision, details, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (uname, role, mod, act, etype, eid, dec, det, now),
            )

    conn.commit()
    return {
        "compounds": conn.execute("SELECT COUNT(*) FROM compounds").fetchone()[0],
        "patients": conn.execute("SELECT COUNT(*) FROM sample_patients").fetchone()[0],
        "batches": conn.execute("SELECT COUNT(*) FROM batches").fetchone()[0],
        "safety_reports": conn.execute("SELECT COUNT(*) FROM safety_reports").fetchone()[0],
        "inventory": conn.execute("SELECT COUNT(*) FROM inventory").fetchone()[0],
    }
