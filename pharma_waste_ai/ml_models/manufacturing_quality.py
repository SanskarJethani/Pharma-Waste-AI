"""Manufacturing Quality Module: Scikit-learn IsolationForest Anomaly Detection."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

SENSOR_FEATURES = ["temperature_c", "pressure_kpa", "humidity_pct", "ph_level"]

# Nominal GMP demonstration operating bands for explainable threshold reporting
NOMINAL_BANDS = {
    "temperature_c": (19.0, 25.0, "°C"),
    "pressure_kpa": (99.0, 104.0, "kPa"),
    "humidity_pct": (35.0, 55.0, "%"),
    "ph_level": (6.7, 7.5, "pH"),
}


def _generate_baseline_sensor_data(n_samples: int = 300, seed: int = 42) -> pd.DataFrame:
    """Generate normal baseline synthetic cleanroom/bioreactor sensor telemetry."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "temperature_c": rng.normal(22.0, 1.0, n_samples),
            "pressure_kpa": rng.normal(101.3, 0.8, n_samples),
            "humidity_pct": rng.normal(45.0, 3.5, n_samples),
            "ph_level": rng.normal(7.1, 0.14, n_samples),
        }
    )


class ManufacturingAnomalyDetector:
    """IsolationForest anomaly detector paired with explainable sensor band checks."""

    def __init__(self) -> None:
        baseline = _generate_baseline_sensor_data()
        self.model = IsolationForest(
            n_estimators=100,
            contamination=0.08,
            random_state=42,
        )
        self.model.fit(baseline)

    def evaluate_reading(self, reading: dict) -> dict:
        """Evaluate sensor telemetry and return Normal/Alert status with explanation."""
        row = pd.DataFrame(
            [
                {
                    "temperature_c": float(reading["temperature_c"]),
                    "pressure_kpa": float(reading["pressure_kpa"]),
                    "humidity_pct": float(reading["humidity_pct"]),
                    "ph_level": float(reading["ph_level"]),
                }
            ]
        )

        # IsolationForest decision_function: negative = anomalous, positive = inlier
        raw_decision = float(self.model.decision_function(row)[0])
        is_if_outlier = int(self.model.predict(row)[0]) == -1

        # Normalize to 0..1 risk score (higher means more anomalous)
        anomaly_score = round(float(np.clip(0.5 - raw_decision * 1.8, 0.01, 0.99)), 4)

        breaches = []
        for col, (low, high, unit) in NOMINAL_BANDS.items():
            val = float(reading[col])
            if val < low or val > high:
                label = col.replace("_", " ").title()
                breaches.append(f"{label} {val:.2f}{unit} outside nominal band ({low}–{high}{unit})")

        if is_if_outlier or breaches:
            quality_status = "Alert"
            reasons = breaches.copy()
            if is_if_outlier:
                reasons.append(f"IsolationForest multivariate anomaly score={anomaly_score:.2f}")
            warning_message = "ALERT: " + "; ".join(reasons) + ". Quarantine & QA inspection recommended."
        else:
            quality_status = "Normal"
            warning_message = (
                f"All sensors within nominal operating bounds (IsolationForest risk={anomaly_score:.2f})."
            )

        return {
            "anomaly_score": anomaly_score,
            "quality_status": quality_status,
            "warning_message": warning_message,
        }

    def get_metadata(self) -> dict:
        """Return model metadata for system monitoring."""
        return {
            "module": "Manufacturing Quality",
            "algorithm": "Scikit-learn IsolationForest + GMP Band Guardrails",
            "training_data": "300 synthetic nominal bioreactor/cleanroom sensor vectors",
            "nominal_bands": NOMINAL_BANDS,
        }


_ANOMALY_MODEL: ManufacturingAnomalyDetector | None = None


def get_manufacturing_model() -> ManufacturingAnomalyDetector:
    """Return a singleton instance of the ManufacturingAnomalyDetector."""
    global _ANOMALY_MODEL
    if _ANOMALY_MODEL is None:
        _ANOMALY_MODEL = ManufacturingAnomalyDetector()
    return _ANOMALY_MODEL
