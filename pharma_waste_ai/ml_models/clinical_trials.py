"""Clinical Trial Module: Transparent Deterministic Rule-Based Eligibility Matching.

NOTE: This module intentionally uses deterministic clinical-criteria rule matching
and transparent scoring (not machine learning) so every eligibility reason is
explicitly auditable.
"""

from __future__ import annotations

import json


def evaluate_patient_eligibility(patient: dict, criteria: dict) -> dict:
    """Match a synthetic patient against trial protocol thresholds with explicit reasons."""
    checks = []

    target_cond = str(criteria["target_condition"]).strip().lower()
    patient_cond = str(patient["condition"]).strip().lower()
    cond_pass = target_cond in patient_cond or patient_cond in target_cond
    checks.append(
        {
            "criterion": "Target Condition",
            "expected": criteria["target_condition"],
            "actual": patient["condition"],
            "passed": cond_pass,
        }
    )

    age = int(patient["age"])
    age_pass = int(criteria["min_age"]) <= age <= int(criteria["max_age"])
    checks.append(
        {
            "criterion": "Age Window",
            "expected": f"{criteria['min_age']}–{criteria['max_age']} yrs",
            "actual": f"{age} yrs",
            "passed": age_pass,
        }
    )

    egfr = float(patient["egfr"])
    egfr_pass = egfr >= float(criteria["min_egfr"])
    checks.append(
        {
            "criterion": "eGFR (Renal)",
            "expected": f">= {criteria['min_egfr']} mL/min",
            "actual": f"{egfr:.1f} mL/min",
            "passed": egfr_pass,
        }
    )

    hba1c = float(patient["hba1c"])
    hba1c_pass = hba1c <= float(criteria["max_hba1c"])
    checks.append(
        {
            "criterion": "HbA1c",
            "expected": f"<= {criteria['max_hba1c']}%",
            "actual": f"{hba1c:.1f}%",
            "passed": hba1c_pass,
        }
    )

    alt = float(patient["alt"])
    alt_pass = alt <= float(criteria["max_alt"])
    checks.append(
        {
            "criterion": "ALT (Hepatic)",
            "expected": f"<= {criteria['max_alt']} U/L",
            "actual": f"{alt:.1f} U/L",
            "passed": alt_pass,
        }
    )

    platelets = float(patient["platelets"])
    plt_pass = platelets >= float(criteria["min_platelets"])
    checks.append(
        {
            "criterion": "Platelet Count",
            "expected": f">= {criteria['min_platelets']} x10^9/L",
            "actual": f"{platelets:.0f} x10^9/L",
            "passed": plt_pass,
        }
    )

    bmi = float(patient["bmi"])
    bmi_pass = bmi <= float(criteria["max_bmi"])
    checks.append(
        {
            "criterion": "BMI",
            "expected": f"<= {criteria['max_bmi']} kg/m^2",
            "actual": f"{bmi:.1f} kg/m^2",
            "passed": bmi_pass,
        }
    )

    passed_count = sum(1 for c in checks if c["passed"])
    total_checks = len(checks)
    match_score = round((passed_count / total_checks) * 100.0, 1)

    if passed_count == total_checks:
        match_status = "Eligible"
    elif cond_pass and passed_count >= 5:
        match_status = "Partial Match"
    else:
        match_status = "Ineligible"

    failed = [f"{c['criterion']} ({c['actual']} vs {c['expected']})" for c in checks if not c["passed"]]
    passed_labels = [c["criterion"] for c in checks if c["passed"]]

    summary_text = (
        f"Rule-Based Trial Matcher ({criteria['trial_code']}): {passed_count}/{total_checks} criteria passed. "
        + ("All protocol thresholds satisfied." if not failed else f"Failed: {'; '.join(failed)}.")
    )

    return {
        "matched_trial_code": criteria["trial_code"],
        "match_status": match_status,
        "match_score": match_score,
        "match_reasons": json.dumps({"summary": summary_text, "checks": checks, "passed_labels": passed_labels}),
        "summary_text": summary_text,
        "checks": checks,
    }


def get_clinical_metadata() -> dict:
    """Return transparent description of the clinical trial matcher."""
    return {
        "module": "Clinical Trials",
        "algorithm": "Deterministic Rule-Based Protocol Criteria Matcher (Explainable Logic, Not ML)",
        "training_data": "None — evaluates synthetic patient records directly against protocol thresholds",
    }
