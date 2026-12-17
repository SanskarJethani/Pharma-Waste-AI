"""Supply Chain Module: Scikit-learn Ridge Time-Series Demand Forecasting."""

from __future__ import annotations

import math
import numpy as np
from sklearn.linear_model import Ridge


def _build_time_features(month_indices: np.ndarray) -> np.ndarray:
    """Create trend + seasonal Fourier features for monthly demand regression."""
    radians = 2.0 * math.pi * (month_indices / 12.0)
    return np.column_stack([month_indices, np.sin(radians), np.cos(radians)])


def forecast_medicine_demand(
    sales_series: list[int],
    current_stock: int,
    safety_stock: int,
    horizon_months: int = 1,
) -> dict:
    """Forecast upcoming demand using Scikit-learn Ridge regression with trend & seasonality."""
    if not sales_series:
        raise ValueError("Historical sales series cannot be empty.")

    months = np.arange(1, len(sales_series) + 1, dtype=float)
    y = np.array(sales_series, dtype=float)

    X = _build_time_features(months)
    model = Ridge(alpha=1.0)
    model.fit(X, y)

    future_months = np.arange(len(sales_series) + 1, len(sales_series) + 1 + horizon_months, dtype=float)
    X_future = _build_time_features(future_months)
    preds = np.maximum(10.0, model.predict(X_future))

    forecasted_demand = int(round(float(np.sum(preds))))
    avg_monthly = float(np.mean(y))
    slope = float(model.coef_[0])

    target_level = forecasted_demand + int(safety_stock)
    suggested_reorder_qty = max(0, target_level - int(current_stock))

    if current_stock < safety_stock or current_stock < 0.5 * forecasted_demand:
        stock_status = "Critical"
    elif current_stock < target_level:
        stock_status = "Low Stock"
    else:
        stock_status = "Healthy"

    trend_dir = "upward" if slope > 2 else "downward" if slope < -2 else "stable"
    explanation = (
        f"Scikit-learn Ridge Regression (trend + annual seasonality) trained on {len(sales_series)} months "
        f"(avg={avg_monthly:.0f}/mo, trend={trend_dir} {slope:+.1f}/mo). "
        f"Next {horizon_months * 30}d forecast={forecasted_demand} units; "
        f"Target (Forecast + Safety {safety_stock})={target_level}; "
        f"Suggested Reorder=max(0, {target_level} - {current_stock})={suggested_reorder_qty} units."
    )

    return {
        "forecasted_demand_30d": forecasted_demand,
        "suggested_reorder_qty": suggested_reorder_qty,
        "stock_status": stock_status,
        "forecast_explanation": explanation,
        "monthly_predictions": [int(round(p)) for p in preds],
    }


def get_supply_chain_metadata() -> dict:
    """Return metadata for the supply chain forecasting model."""
    return {
        "module": "Supply Chain",
        "algorithm": "Scikit-learn Ridge Regression (Linear Trend + Fourier Seasonality)",
        "training_data": "12-month synthetic regional medicine sales series per SKU",
    }
