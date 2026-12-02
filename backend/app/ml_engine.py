"""Modular Machine Learning Engine for HIDPA - DrainGuard AI.

Includes:
- Synthetic demonstration dataset generator (clearly labelled as synthetic).
- Blockage Detection (Random Forest Classifier).
- Flood Risk Forecasting (Random Forest + XGBoost ensemble).
- Sensor Anomaly Detection (Isolation Forest).
- Root Cause Analysis (Evidence-based probable cause inference).
- Model evaluation metrics (Accuracy, Precision, Recall, F1, Confusion Matrix, MAE, RMSE, R2).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier, XGBRegressor

MODEL_DIR = Path(__file__).resolve().parents[1] / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
BUNDLE_PATH = MODEL_DIR / "drainguard_ml_bundle.joblib"

BLOCKAGE_CLASSES = ["Normal", "Low", "Medium", "High", "Critical"]
FLOOD_CLASSES = ["Safe", "Low", "Moderate", "High", "Critical"]


def generate_synthetic_dataset(n_samples: int = 1200, seed: int = 42) -> pd.DataFrame:
    """Generate clearly labelled synthetic demonstration data for training/evaluation.

    Note: This is synthetic demonstration data. It does NOT represent real-world
    validated municipal flood telemetry and is intended for academic demonstration
    until replaced by labelled municipal datasets.
    """
    rng = np.random.default_rng(seed)
    rainfall = rng.gamma(shape=1.8, scale=14.0, size=n_samples).clip(0, 120)
    capacity = rng.uniform(350, 700, size=n_samples)
    blockage_pct = rng.beta(a=1.4, b=3.2, size=n_samples) * 100.0
    flow1 = (capacity * 0.45 + rainfall * 2.4 + rng.normal(0, 12, n_samples)).clip(10, 800)
    flow2 = (flow1 * (1.0 - blockage_pct / 115.0) + rng.normal(0, 8, n_samples)).clip(5, 800)
    water_level = (
        18.0
        + 0.48 * blockage_pct
        + 0.35 * rainfall
        + 0.04 * (flow1 - flow2)
        + rng.normal(0, 4.5, n_samples)
    ).clip(5, 100)

    flow_ratio = np.where(flow1 > 0, flow2 / flow1, 1.0)
    flow_diff = flow1 - flow2

    # Blockage severity label
    blockage_label = np.select(
        [
            blockage_pct < 15,
            blockage_pct < 35,
            blockage_pct < 60,
            blockage_pct < 80,
        ],
        [0, 1, 2, 3],
        default=4,
    )

    # Flood risk score (0..100)
    risk_score = (
        0.42 * water_level
        + 0.30 * blockage_pct
        + 0.28 * (rainfall / 1.2)
        - 0.02 * (capacity - 400) / 3.0
        + rng.normal(0, 3.0, n_samples)
    ).clip(0, 100)

    flood_label = np.select(
        [
            risk_score < 22,
            risk_score < 42,
            risk_score < 64,
            risk_score < 82,
        ],
        [0, 1, 2, 3],
        default=4,
    )

    return pd.DataFrame(
        {
            "water_level_pct": water_level,
            "flow1_lpm": flow1,
            "flow2_lpm": flow2,
            "flow_diff": flow_diff,
            "flow_ratio": flow_ratio,
            "rainfall_mm_hr": rainfall,
            "capacity_lpm": capacity,
            "blockage_pct": blockage_pct,
            "blockage_label": blockage_label,
            "flood_label": flood_label,
            "risk_score": risk_score,
            "data_source": "SYNTHETIC_DEMO",
        }
    )


class DrainGuardMLEngine:
    def __init__(self) -> None:
        self.bundle: Optional[Dict[str, Any]] = None
        if BUNDLE_PATH.exists():
            try:
                self.bundle = joblib.load(BUNDLE_PATH)
            except Exception:
                self.bundle = None
        if self.bundle is None:
            self.train_and_save()

    def train_and_save(self, df: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        if df is None:
            df = generate_synthetic_dataset()

        b_features = ["water_level_pct", "flow1_lpm", "flow2_lpm", "flow_diff", "flow_ratio", "rainfall_mm_hr", "capacity_lpm"]
        f_features = b_features + ["blockage_pct"]

        X_b = df[b_features]
        y_b = df["blockage_label"]
        Xb_train, Xb_test, yb_train, yb_test = train_test_split(X_b, y_b, test_size=0.2, random_state=42, stratify=y_b)

        blockage_clf = RandomForestClassifier(n_estimators=120, max_depth=10, random_state=42)
        blockage_clf.fit(Xb_train, yb_train)
        yb_pred = blockage_clf.predict(Xb_test)

        X_f = df[f_features]
        y_f = df["flood_label"]
        y_r = df["risk_score"]
        Xf_train, Xf_test, yf_train, yf_test, yr_train, yr_test = train_test_split(
            X_f, y_f, y_r, test_size=0.2, random_state=42, stratify=y_f
        )

        flood_rf = RandomForestClassifier(n_estimators=120, max_depth=10, random_state=42)
        flood_rf.fit(Xf_train, yf_train)

        flood_xgb = XGBClassifier(
            n_estimators=100, max_depth=5, learning_rate=0.08, eval_metric="mlogloss", random_state=42
        )
        flood_xgb.fit(Xf_train, yf_train)

        risk_reg = XGBRegressor(n_estimators=100, max_depth=5, learning_rate=0.08, random_state=42)
        risk_reg.fit(Xf_train, yr_train)

        # Ensemble prediction on test set
        rf_probs = flood_rf.predict_proba(Xf_test)
        xgb_probs = flood_xgb.predict_proba(Xf_test)
        ens_probs = (rf_probs + xgb_probs) / 2.0
        yf_pred = np.argmax(ens_probs, axis=1)
        yr_pred = risk_reg.predict(Xf_test)

        anomaly_iso = IsolationForest(contamination=0.06, random_state=42)
        anomaly_iso.fit(Xb_train)

        metrics = {
            "dataset_type": "SYNTHETIC_DEMO",
            "n_train": int(len(Xf_train)),
            "n_test": int(len(Xf_test)),
            "blockage_classification": {
                "accuracy": round(float(accuracy_score(yb_test, yb_pred)), 4),
                "precision": round(float(precision_score(yb_test, yb_pred, average="weighted", zero_division=0)), 4),
                "recall": round(float(recall_score(yb_test, yb_pred, average="weighted", zero_division=0)), 4),
                "f1_score": round(float(f1_score(yb_test, yb_pred, average="weighted", zero_division=0)), 4),
                "confusion_matrix": confusion_matrix(yb_test, yb_pred).tolist(),
            },
            "flood_classification": {
                "accuracy": round(float(accuracy_score(yf_test, yf_pred)), 4),
                "precision": round(float(precision_score(yf_test, yf_pred, average="weighted", zero_division=0)), 4),
                "recall": round(float(recall_score(yf_test, yf_pred, average="weighted", zero_division=0)), 4),
                "f1_score": round(float(f1_score(yf_test, yf_pred, average="weighted", zero_division=0)), 4),
                "confusion_matrix": confusion_matrix(yf_test, yf_pred).tolist(),
            },
            "flood_regression": {
                "mae": round(float(mean_absolute_error(yr_test, yr_pred)), 4),
                "rmse": round(float(root_mean_squared_error(yr_test, yr_pred)), 4),
                "r2": round(float(r2_score(yr_test, yr_pred)), 4),
            },
        }

        self.bundle = {
            "blockage_clf": blockage_clf,
            "flood_rf": flood_rf,
            "flood_xgb": flood_xgb,
            "risk_reg": risk_reg,
            "anomaly_iso": anomaly_iso,
            "b_features": b_features,
            "f_features": f_features,
            "metrics": metrics,
        }
        joblib.dump(self.bundle, BUNDLE_PATH)
        return metrics

    def get_metrics(self) -> Dict[str, Any]:
        return self.bundle["metrics"] if self.bundle else {}

    def predict_blockage(
        self,
        water_level_pct: float,
        flow1_lpm: float,
        flow2_lpm: float,
        rainfall_mm_hr: float,
        capacity_lpm: float = 500.0,
    ) -> Dict[str, Any]:
        flow_diff = flow1_lpm - flow2_lpm
        flow_ratio = (flow2_lpm / flow1_lpm) if flow1_lpm > 0 else 1.0
        X = pd.DataFrame(
            [[water_level_pct, flow1_lpm, flow2_lpm, flow_diff, flow_ratio, rainfall_mm_hr, capacity_lpm]],
            columns=self.bundle["b_features"],
        )
        probs = self.bundle["blockage_clf"].predict_proba(X)[0]
        idx = int(np.argmax(probs))
        severity = BLOCKAGE_CLASSES[idx]
        confidence = round(float(probs[idx]) * 100.0, 1)

        recommendations = {
            "Normal": "No obstruction detected. Continue routine telemetry monitoring.",
            "Low": "Minor flow attenuation observed. Schedule routine grate check within 7 days.",
            "Medium": "Moderate flow restriction. Dispatch inspection crew within 48 hours.",
            "High": "Significant blockage likely. Prioritize jetting/cleaning within 12 hours.",
            "Critical": "Severe obstruction detected. Immediate emergency crew dispatch required.",
        }
        return {
            "severity": severity,
            "confidence": confidence,
            "flow_ratio": round(flow_ratio, 3),
            "flow_difference": round(flow_diff, 2),
            "recommendation": recommendations[severity],
            "note": "Predicted from hydraulic telemetry; physical waste type requires visual/camera inspection.",
        }

    def predict_flood(
        self,
        rainfall_mm_hr: float,
        water_level_pct: float,
        flow_rate_lpm: float,
        capacity_lpm: float,
        blockage_pct: float,
    ) -> Dict[str, Any]:
        flow2 = flow_rate_lpm * max(0.05, 1.0 - blockage_pct / 110.0)
        flow_diff = flow_rate_lpm - flow2
        flow_ratio = flow2 / flow_rate_lpm if flow_rate_lpm > 0 else 1.0
        X = pd.DataFrame(
            [[water_level_pct, flow_rate_lpm, flow2, flow_diff, flow_ratio, rainfall_mm_hr, capacity_lpm, blockage_pct]],
            columns=self.bundle["f_features"],
        )
        rf_p = self.bundle["flood_rf"].predict_proba(X)[0]
        xgb_p = self.bundle["flood_xgb"].predict_proba(X)[0]
        ens_p = (rf_p + xgb_p) / 2.0
        idx = int(np.argmax(ens_p))
        risk_category = FLOOD_CLASSES[idx]
        confidence = round(float(ens_p[idx]) * 100.0, 1)
        risk_prob = round(float(np.clip(self.bundle["risk_reg"].predict(X)[0], 0, 100)), 1)

        drivers = []
        if water_level_pct >= 70:
            drivers.append(f"elevated water level ({water_level_pct:.1f}%)")
        if blockage_pct >= 40:
            drivers.append(f"substantial blockage ({blockage_pct:.1f}%)")
        if rainfall_mm_hr >= 25:
            drivers.append(f"heavy rainfall ({rainfall_mm_hr:.1f} mm/hr)")
        if flow_rate_lpm > capacity_lpm * 0.85:
            drivers.append("flow approaching pipe capacity")
        explanation = (
            f"Risk classified as {risk_category} ({risk_prob}% score) driven by "
            + (", ".join(drivers) if drivers else "nominal hydraulic load and clear channel capacity")
            + "."
        )
        return {
            "risk_category": risk_category,
            "risk_probability": risk_prob,
            "confidence": confidence,
            "model_used": "RandomForest + XGBoost Ensemble",
            "explanation": explanation,
        }

    def analyze_root_cause(
        self,
        water_level_pct: float,
        flow1_lpm: float,
        flow2_lpm: float,
        rainfall_mm_hr: float,
        capacity_lpm: float,
        is_sensor_faulty: bool = False,
    ) -> Dict[str, Any]:
        flow_ratio = (flow2_lpm / flow1_lpm) if flow1_lpm > 0 else 1.0
        evidence: List[str] = []
        candidates: List[Tuple[str, float]] = []

        if is_sensor_faulty or flow1_lpm < 0 or water_level_pct < 0 or water_level_pct > 100:
            candidates.append(("Sensor malfunction", 88.0))
            evidence.append("Out-of-range or frozen sensor telemetry detected")

        if rainfall_mm_hr >= 35 and water_level_pct >= 65 and flow_ratio >= 0.75:
            candidates.append(("Heavy rainfall", 82.0))
            evidence.append(f"High rainfall intensity ({rainfall_mm_hr:.1f} mm/hr) with proportional downstream flow")

        if flow_ratio < 0.55 and water_level_pct >= 55:
            candidates.append(("Plastic waste", 74.0))
            candidates.append(("Mud and sand", 64.0))
            evidence.append(f"Sharp downstream flow drop (ratio {flow_ratio:.2f}) with rising upstream level ({water_level_pct:.1f}%)")
        elif flow_ratio < 0.78 and rainfall_mm_hr > 10:
            candidates.append(("Leaves", 68.0))
            candidates.append(("Plastic waste", 55.0))
            evidence.append(f"Moderate flow attenuation (ratio {flow_ratio:.2f}) during wet weather")

        if flow1_lpm > capacity_lpm * 0.9:
            candidates.append(("Reduced drainage capacity", 71.0))
            evidence.append(f"Inflow ({flow1_lpm:.1f} L/min) near or exceeding rated capacity ({capacity_lpm:.1f} L/min)")

        if not candidates:
            candidates.append(("Unknown obstruction", 42.0))
            evidence.append("Telemetry within nominal bounds; no strong obstruction signature")

        candidates.sort(key=lambda x: x[1], reverse=True)
        primary, conf = candidates[0]
        alternatives = [{"cause": c, "confidence": s} for c, s in candidates[1:4]]

        actions = {
            "Sensor malfunction": "Verify ESP32/ultrasonic wiring, power supply, and recalibrate sensor.",
            "Heavy rainfall": "Monitor downstream retention basins and activate overflow relief if needed.",
            "Plastic waste": "Dispatch grate-clearing team to remove probable surface/culvert debris.",
            "Mud and sand": "Schedule high-pressure hydro-jetting and silt trap desilting.",
            "Leaves": "Clear storm drain inlet grates and sweep surrounding curb.",
            "Reduced drainage capacity": "Evaluate structural capacity upgrade or upstream flow diversion.",
            "Unknown obstruction": "Perform routine visual inspection at next scheduled maintenance window.",
        }
        return {
            "primary_cause": primary,
            "alternative_causes": alternatives,
            "supporting_evidence": evidence,
            "confidence": conf,
            "recommended_action": actions.get(primary, "Inspect drainage node."),
            "analysis_method": "RULE_BASED_HYDRAULIC",
            "is_ml_prediction": False,
            "disclaimer": "Rule-based hydraulic inference (not a trained ML prediction); physical inspection required for confirmation.",
        }

    def detect_sensor_anomaly(
        self,
        water_level_pct: float,
        flow1_lpm: float,
        flow2_lpm: float,
        rainfall_mm_hr: float,
        capacity_lpm: float = 500.0,
    ) -> Tuple[bool, Optional[str]]:
        flow_diff = flow1_lpm - flow2_lpm
        flow_ratio = (flow2_lpm / flow1_lpm) if flow1_lpm > 0 else 1.0
        X = pd.DataFrame(
            [[water_level_pct, flow1_lpm, flow2_lpm, flow_diff, flow_ratio, rainfall_mm_hr, capacity_lpm]],
            columns=self.bundle["b_features"],
        )
        pred = int(self.bundle["anomaly_iso"].predict(X)[0])
        if pred == -1:
            return True, "Isolation Forest detected multivariate telemetry anomaly"
        return False, None


ml_engine = DrainGuardMLEngine()
