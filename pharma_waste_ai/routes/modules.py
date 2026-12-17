"""Routes and APIs for all 5 Pharmaceutical AI / Analytics modules."""

from __future__ import annotations

import json
from flask import Blueprint, jsonify, render_template, request, session
from database.db import get_db
from ml_models.clinical_trials import evaluate_patient_eligibility, get_clinical_metadata
from ml_models.drug_discovery import get_drug_discovery_model
from ml_models.manufacturing_quality import get_manufacturing_model
from ml_models.pharmacovigilance import analyze_adverse_event_report, get_pharmacovigilance_metadata
from ml_models.supply_chain import forecast_medicine_demand, get_supply_chain_metadata
from utils.audit import log_activity, utc_now_iso
from utils.auth import login_required
from utils.validators import parse_float, parse_int, require_non_empty

modules_bp = Blueprint("modules", __name__)


def _next_code(db, table: str, col: str, prefix: str) -> str:
    """Generate a sequential unique code like CMP-1013."""
    count = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] + 1
    while True:
        candidate = f"{prefix}{count:03d}"
        exists = db.execute(f"SELECT 1 FROM {table} WHERE {col} = ?", (candidate,)).fetchone()
        if not exists:
            return candidate
        count += 1


# =====================================================================
# 1. DRUG DISCOVERY MODULE (Scikit-learn RandomForestClassifier)
# =====================================================================
@modules_bp.route("/drug-discovery")
@login_required
def drug_discovery_page():
    db = get_db()
    compounds = [
        dict(r)
        for r in db.execute("SELECT * FROM compounds ORDER BY prediction_score DESC, id DESC").fetchall()
    ]
    model_meta = get_drug_discovery_model().get_metadata()
    return render_template(
        "drug_discovery.html",
        compounds=compounds,
        model_meta=model_meta,
        active_page="drug_discovery",
    )


@modules_bp.route("/api/drug-discovery/compounds")
@login_required
def api_list_compounds():
    db = get_db()
    rows = [
        dict(r)
        for r in db.execute("SELECT * FROM compounds ORDER BY prediction_score DESC, id DESC").fetchall()
    ]
    return jsonify({"compounds": rows, "metadata": get_drug_discovery_model().get_metadata()})


@modules_bp.route("/api/drug-discovery/predict", methods=["POST"])
@login_required
def api_predict_compound():
    payload = request.get_json(silent=True) or {}
    try:
        name = require_non_empty(payload.get("name", ""), "Compound Name", max_len=80)
        target_pathway = require_non_empty(payload.get("target_pathway", ""), "Target Pathway", max_len=80)
        mw = parse_float(payload.get("molecular_weight"), "Molecular Weight", 50.0, 1500.0)
        logp = parse_float(payload.get("logp"), "LogP", -5.0, 12.0)
        sol = parse_float(payload.get("solubility_mg_ml"), "Solubility (mg/mL)", 0.01, 200.0)
        hbd = parse_int(payload.get("h_bond_donors"), "H-Bond Donors", 0, 20)
        hba = parse_int(payload.get("h_bond_acceptors"), "H-Bond Acceptors", 0, 30)
        tpsa = parse_float(payload.get("tpsa"), "TPSA", 0.0, 400.0)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    model = get_drug_discovery_model()
    pred = model.predict_compound(
        {
            "molecular_weight": mw,
            "logp": logp,
            "solubility_mg_ml": sol,
            "h_bond_donors": hbd,
            "h_bond_acceptors": hba,
            "tpsa": tpsa,
        }
    )

    db = get_db()
    code = _next_code(db, "compounds", "compound_code", "CMP-1")
    now = utc_now_iso()
    cur = db.execute(
        """
        INSERT INTO compounds (
            compound_code, name, target_pathway, molecular_weight, logp,
            solubility_mg_ml, h_bond_donors, h_bond_acceptors, tpsa,
            predicted_activity, prediction_score, model_explanation,
            review_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (
            code, name, target_pathway, mw, logp, sol, hbd, hba, tpsa,
            pred["predicted_activity"], pred["prediction_score"], pred["model_explanation"], now,
        ),
    )
    new_id = cur.lastrowid

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Drug Discovery",
        action="ML_PREDICTION",
        entity_type="compound",
        entity_id=code,
        details=f"Predicted {pred['predicted_activity']} activity (score={pred['prediction_score']}) for {name}.",
    )

    row = dict(db.execute("SELECT * FROM compounds WHERE id = ?", (new_id,)).fetchone())
    return jsonify({"status": "ok", "compound": row, "probabilities": pred["probabilities"]}), 201


# =====================================================================
# 2. CLINICAL TRIAL MODULE (Transparent Rule-Based Eligibility Engine)
# =====================================================================
@modules_bp.route("/clinical-trials")
@login_required
def clinical_trials_page():
    db = get_db()
    criteria = [dict(r) for r in db.execute("SELECT * FROM trial_criteria ORDER BY id ASC").fetchall()]
    patients = [dict(r) for r in db.execute("SELECT * FROM sample_patients ORDER BY match_score DESC, id DESC").fetchall()]
    for p in patients:
        try:
            p["parsed_reasons"] = json.loads(p["match_reasons"])
        except (ValueError, TypeError):
            p["parsed_reasons"] = {"summary": p["match_reasons"], "checks": []}
    return render_template(
        "clinical_trials.html",
        criteria=criteria,
        patients=patients,
        meta=get_clinical_metadata(),
        active_page="clinical_trials",
    )


@modules_bp.route("/api/clinical-trials/patients")
@login_required
def api_list_patients():
    db = get_db()
    patients = [dict(r) for r in db.execute("SELECT * FROM sample_patients ORDER BY match_score DESC, id DESC").fetchall()]
    criteria = [dict(r) for r in db.execute("SELECT * FROM trial_criteria ORDER BY id ASC").fetchall()]
    return jsonify({"patients": patients, "criteria": criteria, "metadata": get_clinical_metadata()})


@modules_bp.route("/api/clinical-trials/match", methods=["POST"])
@login_required
def api_match_patient():
    payload = request.get_json(silent=True) or {}
    try:
        trial_code = require_non_empty(payload.get("trial_code", ""), "Trial Protocol", max_len=40)
        age = parse_int(payload.get("age"), "Age", 18, 100)
        gender = require_non_empty(payload.get("gender", "Other"), "Gender", max_len=20)
        condition = require_non_empty(payload.get("condition", ""), "Synthetic Condition", max_len=100)
        egfr = parse_float(payload.get("egfr"), "eGFR", 5.0, 200.0)
        hba1c = parse_float(payload.get("hba1c"), "HbA1c", 3.0, 18.0)
        alt = parse_float(payload.get("alt"), "ALT", 5.0, 500.0)
        platelets = parse_float(payload.get("platelets"), "Platelets", 20.0, 800.0)
        bmi = parse_float(payload.get("bmi"), "BMI", 12.0, 70.0)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    db = get_db()
    crit_row = db.execute("SELECT * FROM trial_criteria WHERE trial_code = ?", (trial_code,)).fetchone()
    if crit_row is None:
        return jsonify({"error": f"Trial protocol '{trial_code}' not found."}), 404

    result = evaluate_patient_eligibility(
        {
            "age": age, "gender": gender, "condition": condition,
            "egfr": egfr, "hba1c": hba1c, "alt": alt, "platelets": platelets, "bmi": bmi,
        },
        dict(crit_row),
    )

    pcode = _next_code(db, "sample_patients", "patient_code", "SYN-PAT-")
    now = utc_now_iso()
    cur = db.execute(
        """
        INSERT INTO sample_patients (
            patient_code, age, gender, condition, egfr, hba1c, alt, platelets, bmi,
            matched_trial_code, match_status, match_score, match_reasons,
            review_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (
            pcode, age, gender, condition, egfr, hba1c, alt, platelets, bmi,
            result["matched_trial_code"], result["match_status"], result["match_score"],
            result["match_reasons"], now,
        ),
    )
    new_id = cur.lastrowid

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Clinical Trials",
        action="RULE_MATCH",
        entity_type="sample_patient",
        entity_id=pcode,
        details=f"Evaluated synthetic patient {pcode} against {trial_code}: {result['match_status']} ({result['match_score']}%).",
    )

    row = dict(db.execute("SELECT * FROM sample_patients WHERE id = ?", (new_id,)).fetchone())
    row["parsed_reasons"] = json.loads(row["match_reasons"])
    return jsonify({"status": "ok", "patient": row}), 201


@modules_bp.route("/api/clinical-trials/rematch", methods=["POST"])
@login_required
def api_rematch_all_patients():
    """Re-evaluate all existing synthetic patients against a selected trial protocol."""
    payload = request.get_json(silent=True) or {}
    try:
        trial_code = require_non_empty(payload.get("trial_code", ""), "Trial Protocol", max_len=40)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    db = get_db()
    crit_row = db.execute("SELECT * FROM trial_criteria WHERE trial_code = ?", (trial_code,)).fetchone()
    if crit_row is None:
        return jsonify({"error": f"Trial protocol '{trial_code}' not found."}), 404

    criteria_dict = dict(crit_row)
    patients = db.execute("SELECT * FROM sample_patients").fetchall()
    for p in patients:
        res = evaluate_patient_eligibility(dict(p), criteria_dict)
        db.execute(
            """
            UPDATE sample_patients
            SET matched_trial_code = ?, match_status = ?, match_score = ?, match_reasons = ?
            WHERE id = ?
            """,
            (res["matched_trial_code"], res["match_status"], res["match_score"], res["match_reasons"], p["id"]),
        )

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Clinical Trials",
        action="BATCH_REMATCH",
        entity_type="trial_criteria",
        entity_id=trial_code,
        details=f"Re-matched all {len(patients)} synthetic patients against {trial_code}.",
    )
    return jsonify({"status": "ok", "updated_count": len(patients), "trial_code": trial_code})


@modules_bp.route("/api/clinical-trials/criteria", methods=["POST"])
@login_required
def api_create_criteria():
    """Create a custom trial protocol criteria set."""
    payload = request.get_json(silent=True) or {}
    try:
        title = require_non_empty(payload.get("title", ""), "Protocol Title", max_len=120)
        target_condition = require_non_empty(payload.get("target_condition", ""), "Target Condition", max_len=100)
        min_age = parse_int(payload.get("min_age"), "Min Age", 18, 95)
        max_age = parse_int(payload.get("max_age"), "Max Age", min_age, 100)
        min_egfr = parse_float(payload.get("min_egfr"), "Min eGFR", 5.0, 180.0)
        max_hba1c = parse_float(payload.get("max_hba1c"), "Max HbA1c", 4.0, 16.0)
        max_alt = parse_float(payload.get("max_alt"), "Max ALT", 10.0, 300.0)
        min_platelets = parse_float(payload.get("min_platelets"), "Min Platelets", 20.0, 500.0)
        max_bmi = parse_float(payload.get("max_bmi"), "Max BMI", 18.0, 60.0)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    db = get_db()
    code = _next_code(db, "trial_criteria", "trial_code", "TRIAL-CUS-")
    now = utc_now_iso()
    db.execute(
        """
        INSERT INTO trial_criteria (
            trial_code, title, target_condition, min_age, max_age,
            min_egfr, max_hba1c, max_alt, min_platelets, max_bmi, is_active, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (code, title, target_condition, min_age, max_age, min_egfr, max_hba1c, max_alt, min_platelets, max_bmi, now),
    )

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Clinical Trials",
        action="CREATE_CRITERIA",
        entity_type="trial_criteria",
        entity_id=code,
        details=f"Created trial protocol {code} ({title}) for {target_condition}.",
    )
    row = dict(db.execute("SELECT * FROM trial_criteria WHERE trial_code = ?", (code,)).fetchone())
    return jsonify({"status": "ok", "criteria": row}), 201


# =====================================================================
# 3. MANUFACTURING QUALITY MODULE (IsolationForest Anomaly Detection)
# =====================================================================
@modules_bp.route("/manufacturing-quality")
@login_required
def manufacturing_page():
    db = get_db()
    batches = [dict(r) for r in db.execute("SELECT * FROM batches ORDER BY id DESC").fetchall()]
    model_meta = get_manufacturing_model().get_metadata()
    return render_template(
        "manufacturing.html",
        batches=batches,
        model_meta=model_meta,
        active_page="manufacturing",
    )


@modules_bp.route("/api/manufacturing/batches")
@login_required
def api_list_batches():
    db = get_db()
    batches = [dict(r) for r in db.execute("SELECT * FROM batches ORDER BY id DESC").fetchall()]
    return jsonify({"batches": batches, "metadata": get_manufacturing_model().get_metadata()})


@modules_bp.route("/api/manufacturing/evaluate", methods=["POST"])
@login_required
def api_evaluate_batch():
    payload = request.get_json(silent=True) or {}
    try:
        product_name = require_non_empty(payload.get("product_name", ""), "Product Name", max_len=100)
        facility_line = require_non_empty(payload.get("facility_line", ""), "Facility Line", max_len=80)
        temp = parse_float(payload.get("temperature_c"), "Temperature (°C)", -20.0, 80.0)
        press = parse_float(payload.get("pressure_kpa"), "Pressure (kPa)", 50.0, 150.0)
        hum = parse_float(payload.get("humidity_pct"), "Humidity (%)", 0.0, 100.0)
        ph = parse_float(payload.get("ph_level"), "pH Level", 0.0, 14.0)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    model = get_manufacturing_model()
    eval_res = model.evaluate_reading(
        {"temperature_c": temp, "pressure_kpa": press, "humidity_pct": hum, "ph_level": ph}
    )

    db = get_db()
    bcode = _next_code(db, "batches", "batch_code", "BATCH-2026-")
    now = utc_now_iso()
    cur = db.execute(
        """
        INSERT INTO batches (
            batch_code, product_name, facility_line, temperature_c, pressure_kpa,
            humidity_pct, ph_level, anomaly_score, quality_status, warning_message,
            recorded_at, review_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
        """,
        (
            bcode, product_name, facility_line, temp, press, hum, ph,
            eval_res["anomaly_score"], eval_res["quality_status"], eval_res["warning_message"], now,
        ),
    )
    new_id = cur.lastrowid

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Manufacturing Quality",
        action="ANOMALY_SCAN",
        entity_type="batch",
        entity_id=bcode,
        details=f"Scanned {bcode} ({product_name}): {eval_res['quality_status']} (score={eval_res['anomaly_score']}).",
    )

    row = dict(db.execute("SELECT * FROM batches WHERE id = ?", (new_id,)).fetchone())
    return jsonify({"status": "ok", "batch": row}), 201


# =====================================================================
# 4. PHARMACOVIGILANCE MODULE (Transparent NLP Text Extraction)
# =====================================================================
@modules_bp.route("/pharmacovigilance")
@login_required
def pharmacovigilance_page():
    db = get_db()
    reports = [dict(r) for r in db.execute("SELECT * FROM safety_reports ORDER BY id DESC").fetchall()]
    return render_template(
        "pharmacovigilance.html",
        reports=reports,
        meta=get_pharmacovigilance_metadata(),
        active_page="pharmacovigilance",
    )


@modules_bp.route("/api/pharmacovigilance/reports")
@login_required
def api_list_reports():
    db = get_db()
    reports = [dict(r) for r in db.execute("SELECT * FROM safety_reports ORDER BY id DESC").fetchall()]
    return jsonify({"reports": reports, "metadata": get_pharmacovigilance_metadata()})


@modules_bp.route("/api/pharmacovigilance/analyze", methods=["POST"])
@login_required
def api_analyze_report():
    payload = request.get_json(silent=True) or {}
    try:
        reporter_type = require_non_empty(
            payload.get("reporter_type", "Simulated Clinician Report"), "Reporter Type", max_len=80
        )
        report_text = require_non_empty(payload.get("report_text", ""), "Adverse Event Report Text", max_len=2000)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    nlp = analyze_adverse_event_report(report_text)

    db = get_db()
    rcode = _next_code(db, "safety_reports", "report_code", "PV-SYN-")
    now = utc_now_iso()
    cur = db.execute(
        """
        INSERT INTO safety_reports (
            report_code, reporter_type, report_text, extracted_drug,
            extracted_reaction, extracted_timing, severity_level,
            flagged_for_review, extraction_explanation, review_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (
            rcode, reporter_type, report_text, nlp["extracted_drug"],
            nlp["extracted_reaction"], nlp["extracted_timing"], nlp["severity_level"],
            nlp["flagged_for_review"], nlp["extraction_explanation"], now,
        ),
    )
    new_id = cur.lastrowid

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Pharmacovigilance",
        action="NLP_EXTRACTION",
        entity_type="safety_report",
        entity_id=rcode,
        details=f"Extracted drug='{nlp['extracted_drug']}', reaction='{nlp['extracted_reaction']}', severity={nlp['severity_level']}.",
    )

    row = dict(db.execute("SELECT * FROM safety_reports WHERE id = ?", (new_id,)).fetchone())
    return jsonify({"status": "ok", "report": row}), 201


# =====================================================================
# 5. SUPPLY CHAIN MODULE (Ridge Regression Demand Forecasting)
# =====================================================================
@modules_bp.route("/supply-chain")
@login_required
def supply_chain_page():
    db = get_db()
    inventory = [dict(r) for r in db.execute("SELECT * FROM inventory ORDER BY suggested_reorder_qty DESC, id ASC").fetchall()]
    sales_rows = [dict(r) for r in db.execute("SELECT * FROM sales_history ORDER BY sku_code, month_index").fetchall()]
    sales_by_sku: dict[str, list[dict]] = {}
    for row in sales_rows:
        sales_by_sku.setdefault(row["sku_code"], []).append(row)

    return render_template(
        "supply_chain.html",
        inventory=inventory,
        sales_by_sku=sales_by_sku,
        meta=get_supply_chain_metadata(),
        active_page="supply_chain",
    )


@modules_bp.route("/api/supply-chain/inventory")
@login_required
def api_list_inventory():
    db = get_db()
    region = request.args.get("region", "").strip()
    if region and region != "All":
        inventory = [
            dict(r)
            for r in db.execute(
                "SELECT * FROM inventory WHERE region = ? ORDER BY suggested_reorder_qty DESC, id ASC",
                (region,),
            ).fetchall()
        ]
    else:
        inventory = [
            dict(r)
            for r in db.execute("SELECT * FROM inventory ORDER BY suggested_reorder_qty DESC, id ASC").fetchall()
        ]
    sales_rows = [dict(r) for r in db.execute("SELECT * FROM sales_history ORDER BY sku_code, month_index").fetchall()]
    return jsonify({"inventory": inventory, "sales_history": sales_rows, "metadata": get_supply_chain_metadata()})


@modules_bp.route("/api/supply-chain/forecast", methods=["POST"])
@login_required
def api_run_supply_forecast():
    """Recalculate demand forecast and reorder quantity for an SKU using updated stock/horizon."""
    payload = request.get_json(silent=True) or {}
    try:
        sku_code = require_non_empty(payload.get("sku_code", ""), "SKU Code", max_len=40)
        horizon_months = parse_int(payload.get("horizon_months", 1), "Forecast Horizon (Months)", 1, 6)
        current_stock = payload.get("current_stock")
        safety_stock = payload.get("safety_stock")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    db = get_db()
    item = db.execute("SELECT * FROM inventory WHERE sku_code = ?", (sku_code,)).fetchone()
    if item is None:
        return jsonify({"error": f"SKU '{sku_code}' not found."}), 404

    try:
        stock_val = parse_int(current_stock, "Current Stock", 0, 500000) if current_stock is not None else item["current_stock"]
        safety_val = parse_int(safety_stock, "Safety Stock", 0, 100000) if safety_stock is not None else item["safety_stock"]
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    hist_rows = db.execute(
        "SELECT units_sold FROM sales_history WHERE sku_code = ? ORDER BY month_index ASC",
        (sku_code,),
    ).fetchall()
    sales_series = [int(r["units_sold"]) for r in hist_rows]
    if not sales_series:
        return jsonify({"error": f"No historical sales found for SKU '{sku_code}'."}), 400

    fc = forecast_medicine_demand(sales_series, stock_val, safety_val, horizon_months=horizon_months)
    now = utc_now_iso()

    db.execute(
        """
        UPDATE inventory
        SET current_stock = ?, safety_stock = ?, forecasted_demand_30d = ?,
            suggested_reorder_qty = ?, stock_status = ?, forecast_explanation = ?,
            review_status = 'Pending', reviewed_by = NULL, review_note = NULL, updated_at = ?
        WHERE sku_code = ?
        """,
        (
            stock_val,
            safety_val,
            fc["forecasted_demand_30d"],
            fc["suggested_reorder_qty"],
            fc["stock_status"],
            fc["forecast_explanation"],
            now,
            sku_code,
        ),
    )

    log_activity(
        db,
        username=session["username"],
        user_role=session["role"],
        module="Supply Chain",
        action="DEMAND_FORECAST",
        entity_type="inventory",
        entity_id=sku_code,
        details=(
            f"Forecasted {horizon_months}-month demand={fc['forecasted_demand_30d']} units for {sku_code}; "
            f"stock={stock_val}, suggested reorder={fc['suggested_reorder_qty']} ({fc['stock_status']})."
        ),
    )

    updated = dict(db.execute("SELECT * FROM inventory WHERE sku_code = ?", (sku_code,)).fetchone())
    return jsonify({"status": "ok", "item": updated, "monthly_predictions": fc["monthly_predictions"]})
