"""Drug Discovery ML Module using Scikit-learn RandomForestClassifier on synthetic descriptors."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

FEATURE_COLUMNS = [
    "molecular_weight",
    "logp",
    "solubility_mg_ml",
    "h_bond_donors",
    "h_bond_acceptors",
    "tpsa",
]


def _build_synthetic_training_data(n_samples: int = 360, seed: int = 42) -> tuple[pd.DataFrame, np.ndarray]:
    """Generate a reproducible synthetic structure-activity benchmark dataset."""
    rng = np.random.default_rng(seed)

    mw = rng.uniform(180, 680, n_samples)
    logp = rng.uniform(-0.5, 6.5, n_samples)
    solubility = rng.uniform(0.05, 18.0, n_samples)
    hbd = rng.integers(0, 7, n_samples)
    hba = rng.integers(1, 12, n_samples)
    tpsa = rng.uniform(20, 175, n_samples)

    # Synthetic SAR scoring function inspired by oral drug-likeness principles
    score = np.zeros(n_samples)
    score += np.where((mw >= 240) & (mw <= 480), 2.0, -1.2)
    score += np.where((logp >= 1.0) & (logp <= 3.8), 2.0, -1.0)
    score += np.where(solubility >= 5.0, 1.8, np.where(solubility >= 1.5, 0.7, -1.3))
    score += np.where(hbd <= 4, 1.0, -1.0)
    score += np.where(hba <= 9, 0.8, -0.9)
    score += np.where((tpsa >= 40) & (tpsa <= 125), 1.4, -0.8)
    score += rng.normal(0, 0.55, n_samples)

    labels = np.where(score >= 5.0, "High", np.where(score >= 1.6, "Medium", "Low"))

    df = pd.DataFrame(
        {
            "molecular_weight": np.round(mw, 2),
            "logp": np.round(logp, 2),
            "solubility_mg_ml": np.round(solubility, 2),
            "h_bond_donors": hbd,
            "h_bond_acceptors": hba,
            "tpsa": np.round(tpsa, 2),
        }
    )
    return df, labels


class DrugDiscoveryModel:
    """Scikit-learn RandomForest classifier for synthetic compound activity prediction."""

    def __init__(self) -> None:
        X_train, y_train = _build_synthetic_training_data()
        self.model = RandomForestClassifier(
            n_estimators=120,
            max_depth=7,
            random_state=42,
        )
        self.model.fit(X_train, y_train)
        self.classes_ = list(self.model.classes_)
        self.feature_importances_ = {
            col: round(float(imp), 4)
            for col, imp in zip(FEATURE_COLUMNS, self.model.feature_importances_)
        }

    def predict_compound(self, compound: dict) -> dict:
        """Predict activity class, ranking score, and explainable feature summary."""
        row = pd.DataFrame(
            [
                {
                    "molecular_weight": float(compound["molecular_weight"]),
                    "logp": float(compound["logp"]),
                    "solubility_mg_ml": float(compound["solubility_mg_ml"]),
                    "h_bond_donors": int(compound["h_bond_donors"]),
                    "h_bond_acceptors": int(compound["h_bond_acceptors"]),
                    "tpsa": float(compound["tpsa"]),
                }
            ]
        )
        probs = self.model.predict_proba(row)[0]
        prob_map = {cls: float(p) for cls, p in zip(self.classes_, probs)}
        predicted_activity = str(self.model.predict(row)[0])

        # Weighted score (0-1) enables consistent ranking across High/Medium/Low classes
        prediction_score = round(
            prob_map.get("High", 0.0) * 1.0
            + prob_map.get("Medium", 0.0) * 0.55
            + prob_map.get("Low", 0.0) * 0.10,
            4,
        )

        notes = []
        mw = float(compound["molecular_weight"])
        logp = float(compound["logp"])
        sol = float(compound["solubility_mg_ml"])
        tpsa = float(compound["tpsa"])
        hbd = int(compound["h_bond_donors"])
        hba = int(compound["h_bond_acceptors"])

        notes.append(
            f"MW {mw:.1f} Da ({'optimal 240-480' if 240 <= mw <= 480 else 'outside optimal 240-480'})"
        )
        notes.append(
            f"LogP {logp:.2f} ({'balanced 1.0-3.8' if 1.0 <= logp <= 3.8 else 'lipophilicity risk'})"
        )
        notes.append(
            f"Solubility {sol:.2f} mg/mL ({'favorable' if sol >= 5.0 else 'moderate' if sol >= 1.5 else 'poor'})"
        )
        notes.append(
            f"TPSA {tpsa:.1f} A^2, HBD={hbd}, HBA={hba}"
        )
        top_feats = sorted(self.feature_importances_.items(), key=lambda x: x[1], reverse=True)[:3]
        top_str = ", ".join(f"{k} ({v*100:.1f}%)" for k, v in top_feats)

        explanation = (
            f"RandomForestClassifier (demo synthetic SAR model) -> {predicted_activity} "
            f"[P(High)={prob_map.get('High', 0):.2f}, P(Med)={prob_map.get('Medium', 0):.2f}, "
            f"P(Low)={prob_map.get('Low', 0):.2f}]. Descriptors: {'; '.join(notes)}. "
            f"Top model drivers: {top_str}."
        )

        return {
            "predicted_activity": predicted_activity,
            "prediction_score": prediction_score,
            "probabilities": {k: round(v, 3) for k, v in prob_map.items()},
            "model_explanation": explanation,
        }

    def get_metadata(self) -> dict:
        """Return model metadata and feature importances for dashboard/admin views."""
        return {
            "module": "Drug Discovery",
            "algorithm": "Scikit-learn RandomForestClassifier (120 trees, max_depth=7)",
            "training_data": "360 synthetic molecular descriptor samples (demo only)",
            "feature_importances": self.feature_importances_,
        }


_DISCOVERY_MODEL: DrugDiscoveryModel | None = None


def get_drug_discovery_model() -> DrugDiscoveryModel:
    """Return a singleton instance of the trained DrugDiscoveryModel."""
    global _DISCOVERY_MODEL
    if _DISCOVERY_MODEL is None:
        _DISCOVERY_MODEL = DrugDiscoveryModel()
    return _DISCOVERY_MODEL
