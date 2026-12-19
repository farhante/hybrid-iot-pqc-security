"""Synthetic baseline training and hybrid rules + Isolation Forest anomaly scoring."""
import numpy as np
from sklearn.ensemble import IsolationForest

FEATURES = ("active_power_kw", "voltage_v", "current_a")


def make_baseline(sample_count=2500, random_state=42):
    """Create repeatable, entirely synthetic baseline readings for the lab."""
    rng = np.random.default_rng(random_state)
    return np.column_stack((
        rng.uniform(0.2, 4.8, sample_count),
        rng.uniform(218.0, 242.0, sample_count),
        rng.uniform(0.5, 20.0, sample_count),
    ))


def fit_model(sample_count=2500, random_state=42):
    baseline = make_baseline(sample_count, random_state)
    model = IsolationForest(
        n_estimators=150,
        contamination=0.03,
        random_state=random_state,
        n_jobs=1,
    )
    model.fit(baseline)
    return model


def analyze_reading(reading: dict, model):
    """Return anomaly assessment with explicit rule reasons and model score."""
    values = [reading.get(name) for name in FEATURES]
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in values):
        raise ValueError("features must be numeric")
    power, voltage, current = [float(value) for value in values]
    if any(not np.isfinite(value) for value in (power, voltage, current)):
        raise ValueError("features must be finite")
    # Hard safety guardrails reject impossible/out-of-lab-range values.
    if not 0 <= power <= 10 or not 180 <= voltage <= 260 or not 0 <= current <= 50:
        raise ValueError("reading outside broad lab bounds")

    reasons = []
    if power < 0.2 or power > 4.8:
        reasons.append("active_power_outside_synthetic_baseline")
    if voltage < 218 or voltage > 242:
        reasons.append("voltage_outside_synthetic_baseline")
    if current < 0.5 or current > 20:
        reasons.append("current_outside_synthetic_baseline")

    vector = np.asarray([[power, voltage, current]], dtype=float)
    model_prediction = int(model.predict(vector)[0])  # -1 means anomaly
    model_score = float(model.decision_function(vector)[0])
    is_anomaly = bool(reasons or model_prediction == -1)
    return {
        "is_anomaly": is_anomaly,
        "rule_reasons": reasons,
        "model_prediction": model_prediction,
        "model_decision_score": model_score,
        "features": dict(zip(FEATURES, (power, voltage, current))),
        "synthetic": True,
    }
