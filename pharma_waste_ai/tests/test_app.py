"""Comprehensive integration & ML/rule-engine tests for Pharma Waste AI."""

from __future__ import annotations

import sqlite3
import pytest
from app import create_app


@pytest.fixture()
def client(tmp_path):
    """Create a test Flask client backed by an isolated temporary SQLite DB."""
    db_file = tmp_path / "test_pharma.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(db_file),
            "SECRET_KEY": "test-secret-key",
        }
    )
    with app.test_client() as test_client:
        yield test_client, str(db_file)


def _login(test_client, username: str, password: str):
    return test_client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )


def test_database_tables_and_seed_counts(client):
    _, db_path = client
    conn = sqlite3.connect(db_path)
    tables = {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    expected = {
        "users",
        "compounds",
        "trial_criteria",
        "sample_patients",
        "batches",
        "safety_reports",
        "inventory",
        "sales_history",
        "activity_log",
    }
    assert expected.issubset(tables)
    assert conn.execute("SELECT COUNT(*) FROM compounds").fetchone()[0] >= 10
    assert conn.execute("SELECT COUNT(*) FROM sample_patients").fetchone()[0] >= 10
    assert conn.execute("SELECT COUNT(*) FROM batches").fetchone()[0] >= 8
    assert conn.execute("SELECT COUNT(*) FROM safety_reports").fetchone()[0] >= 6
    assert conn.execute("SELECT COUNT(*) FROM inventory").fetchone()[0] >= 6
    conn.close()


def test_auth_and_role_based_access(client):
    c, _ = client

    # Unauthenticated requests must redirect on HTML and return 401 on API
    assert c.get("/dashboard").status_code == 302
    assert c.get("/api/dashboard/summary").status_code == 401

    # Invalid password rejected
    bad = _login(c, "admin", "WrongPassword!")
    assert bad.status_code == 401

    # Normal user login succeeds and accesses modules, but blocked from /admin
    ok_user = _login(c, "analyst", "User@123")
    assert ok_user.status_code == 302
    assert c.get("/dashboard").status_code == 200
    assert c.get("/drug-discovery").status_code == 200
    assert c.get("/clinical-trials").status_code == 200
    assert c.get("/manufacturing-quality").status_code == 200
    assert c.get("/pharmacovigilance").status_code == 200
    assert c.get("/supply-chain").status_code == 200
    assert c.get("/admin").status_code == 403
    assert c.get("/api/admin/users").status_code == 403

    # Logout and login as admin
    assert c.get("/logout").status_code == 302
    ok_admin = _login(c, "admin", "Admin@123")
    assert ok_admin.status_code == 302
    assert c.get("/admin").status_code == 200
    assert c.get("/api/admin/monitor").status_code == 200


def test_drug_discovery_predict_and_validation(client):
    c, _ = client
    _login(c, "analyst", "User@123")

    # Invalid input returns 400
    bad = c.post("/api/drug-discovery/predict", json={"name": "", "molecular_weight": -5})
    assert bad.status_code == 400

    res = c.post(
        "/api/drug-discovery/predict",
        json={
            "name": "TestCompound-Alpha",
            "target_pathway": "Kinase Inhibitor",
            "molecular_weight": 350.0,
            "logp": 2.3,
            "solubility_mg_ml": 10.5,
            "h_bond_donors": 2,
            "h_bond_acceptors": 5,
            "tpsa": 75.0,
        },
    )
    assert res.status_code == 201
    data = res.get_json()["compound"]
    assert data["predicted_activity"] in ("High", "Medium", "Low")
    assert 0.0 <= data["prediction_score"] <= 1.0
    assert "RandomForestClassifier" in data["model_explanation"]


def test_clinical_trials_match_criteria_and_rematch(client):
    c, _ = client
    _login(c, "analyst", "User@123")

    res = c.post(
        "/api/clinical-trials/match",
        json={
            "trial_code": "TRIAL-MET-101",
            "age": 49,
            "gender": "Female",
            "condition": "Type 2 Diabetes",
            "egfr": 80.0,
            "hba1c": 7.5,
            "alt": 30.0,
            "platelets": 220.0,
            "bmi": 28.0,
        },
    )
    assert res.status_code == 201
    patient = res.get_json()["patient"]
    assert patient["match_status"] == "Eligible"
    assert patient["match_score"] == 100.0

    # Create custom criteria
    crit_res = c.post(
        "/api/clinical-trials/criteria",
        json={
            "title": "Test Cardio Protocol",
            "target_condition": "Hyperlipidemia",
            "min_age": 30,
            "max_age": 70,
            "min_egfr": 50,
            "max_hba1c": 9.0,
            "max_alt": 50,
            "min_platelets": 140,
            "max_bmi": 36,
        },
    )
    assert crit_res.status_code == 201
    trial_code = crit_res.get_json()["criteria"]["trial_code"]

    rematch = c.post("/api/clinical-trials/rematch", json={"trial_code": trial_code})
    assert rematch.status_code == 200
    assert rematch.get_json()["updated_count"] >= 10


def test_manufacturing_normal_and_alert_anomaly(client):
    c, _ = client
    _login(c, "analyst", "User@123")

    normal_res = c.post(
        "/api/manufacturing/evaluate",
        json={
            "product_name": "Metformin XR",
            "facility_line": "Cleanroom Line A",
            "temperature_c": 22.0,
            "pressure_kpa": 101.3,
            "humidity_pct": 45.0,
            "ph_level": 7.1,
        },
    )
    assert normal_res.status_code == 201
    assert normal_res.get_json()["batch"]["quality_status"] == "Normal"

    alert_res = c.post(
        "/api/manufacturing/evaluate",
        json={
            "product_name": "Amoxicillin Vial",
            "facility_line": "Sterile Fill C1",
            "temperature_c": 31.5,
            "pressure_kpa": 107.2,
            "humidity_pct": 70.0,
            "ph_level": 8.1,
        },
    )
    assert alert_res.status_code == 201
    alert_batch = alert_res.get_json()["batch"]
    assert alert_batch["quality_status"] == "Alert"
    assert "ALERT:" in alert_batch["warning_message"]


def test_pharmacovigilance_nlp_extraction(client):
    c, _ = client
    _login(c, "analyst", "User@123")

    res = c.post(
        "/api/pharmacovigilance/analyze",
        json={
            "reporter_type": "Simulated Clinician Report",
            "report_text": "Synthetic patient had angioedema and anaphylaxis within 20 minutes after taking Amoxicillin 500 mg.",
        },
    )
    assert res.status_code == 201
    rep = res.get_json()["report"]
    assert "Amoxicillin" in rep["extracted_drug"]
    assert "Anaphylaxis" in rep["extracted_reaction"]
    assert "20 minutes" in rep["extracted_timing"].lower()
    assert rep["severity_level"] == "High"
    assert rep["flagged_for_review"] == 1


def test_supply_chain_forecast_and_human_review_audit(client):
    c, db_path = client
    _login(c, "analyst", "User@123")

    fc = c.post(
        "/api/supply-chain/forecast",
        json={
            "sku_code": "SKU-MET-500",
            "horizon_months": 1,
            "current_stock": 200,
            "safety_stock": 450,
        },
    )
    assert fc.status_code == 200
    item = fc.get_json()["item"]
    assert item["stock_status"] == "Critical"
    assert item["suggested_reorder_qty"] > 0

    # Perform Human Review Confirm & Reject and verify activity_log
    rev_ok = c.post(
        "/api/review",
        json={
            "entity_type": "inventory",
            "record_id": item["id"],
            "decision": "Confirmed",
            "note": "Approved simulated PO for SKU-MET-500",
        },
    )
    assert rev_ok.status_code == 200
    assert rev_ok.get_json()["review"]["review_status"] == "Confirmed"

    rev_rej = c.post(
        "/api/review",
        json={
            "entity_type": "compound",
            "record_id": 3,
            "decision": "Rejected",
            "note": "Rejected in test verification",
        },
    )
    assert rev_rej.status_code == 200
    assert rev_rej.get_json()["review"]["review_status"] == "Rejected"

    conn = sqlite3.connect(db_path)
    logs = conn.execute(
        "SELECT decision, details FROM activity_log WHERE action = 'HUMAN_REVIEW' ORDER BY id DESC LIMIT 2"
    ).fetchall()
    conn.close()
    assert len(logs) == 2
    decisions = {r[0] for r in logs}
    assert decisions == {"Confirmed", "Rejected"}


def test_admin_user_lifecycle_and_dataset_inspector(client):
    c, _ = client
    _login(c, "admin", "Admin@123")

    # Create a new user
    create_res = c.post(
        "/api/admin/users",
        json={
            "username": "newscientist",
            "full_name": "Dr. Test User",
            "email": "newscientist@pharmawaste.demo",
            "password": "Password123",
            "role": "user",
        },
    )
    assert create_res.status_code == 201
    uid = create_res.get_json()["user"]["id"]

    # Promote to admin and disable
    patch_res = c.patch(
        f"/api/admin/users/{uid}",
        json={"role": "admin", "is_active": False},
    )
    assert patch_res.status_code == 200
    assert patch_res.get_json()["user"]["role"] == "admin"
    assert patch_res.get_json()["user"]["is_active"] == 0

    # Inspect dataset
    ds_res = c.get("/api/admin/datasets/compounds")
    assert ds_res.status_code == 200
    assert ds_res.get_json()["count"] >= 10

    # Delete created test user
    del_res = c.delete(f"/api/admin/users/{uid}")
    assert del_res.status_code == 200
