"""
Productivity Prediction Engine.

Deliberately ONE model, done properly, rather than five models done
superficially:
  - XGBoost regressor (handles the mixed numeric/categorical, non-linear
    interactions like focus x interruptions, and gives us native feature
    importance + is SHAP-friendly).
  - K-Fold cross-validation, not a single train/test split, so the
    reported metrics are stable estimates rather than lucky splits.
  - SHAP TreeExplainer for per-prediction explainability (the
    "Explainable AI Dashboard" requirement).
"""
import json
import os
from dataclasses import dataclass
from typing import List, Tuple

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

from app.config import settings
from app.ml.seed_data import generate_seed_dataset, CATEGORIES

NUMERIC_FEATURES = [
    "start_hour", "duration_hours", "planned_tasks", "completed_tasks",
    "self_reported_focus", "interruptions", "mood", "day_of_week", "is_weekend",
]
CATEGORICAL_FEATURES = ["task_category"]
ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "productivity_score"

MODEL_PATH = os.path.join(settings.MODEL_DIR, "productivity_model.joblib")
METRICS_PATH = os.path.join(settings.MODEL_DIR, "productivity_metrics.json")


@dataclass
class TrainResult:
    model_version: str
    metrics: dict
    n_samples: int
    used_real_data: bool


def _build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(transformers=[
        ("cat", OneHotEncoder(categories=[CATEGORIES], handle_unknown="ignore"), CATEGORICAL_FEATURES),
    ], remainder="passthrough")

    model = XGBRegressor(
        n_estimators=250,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.85,
        colsample_bytree=0.85,
        reg_lambda=1.0,
        random_state=42,
    )

    return Pipeline([("preprocess", preprocessor), ("model", model)])


def _add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    if "day_of_week" not in df.columns:
        df["day_of_week"] = pd.to_datetime(df["date"]).dt.dayofweek
    if "is_weekend" not in df.columns:
        df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    return df


def cross_validate(df: pd.DataFrame, k: int = 5) -> dict:
    """5-fold CV (or leave-one-out if fewer than 5*2 rows) — real,
    reported evaluation rather than a single arbitrary split."""
    n = len(df)
    k = min(k, max(2, n // 2)) if n < 10 else k
    kf = KFold(n_splits=k, shuffle=True, random_state=42)

    rmses, maes, r2s = [], [], []
    X, y = df[ALL_FEATURES], df[TARGET]

    for train_idx, test_idx in kf.split(X):
        pipe = _build_pipeline()
        pipe.fit(X.iloc[train_idx], y.iloc[train_idx])
        preds = pipe.predict(X.iloc[test_idx])
        rmses.append(float(np.sqrt(mean_squared_error(y.iloc[test_idx], preds))))
        maes.append(float(mean_absolute_error(y.iloc[test_idx], preds)))
        # R2 undefined for k=1 test sample; guard it
        if len(test_idx) > 1:
            r2s.append(float(r2_score(y.iloc[test_idx], preds)))

    return {
        "cv_folds": k,
        "rmse_mean": float(np.mean(rmses)), "rmse_std": float(np.std(rmses)),
        "mae_mean": float(np.mean(maes)), "mae_std": float(np.std(maes)),
        "r2_mean": float(np.mean(r2s)) if r2s else None,
    }


def train(real_sessions: pd.DataFrame | None = None) -> TrainResult:
    seed_df = generate_seed_dataset(n=400)

    used_real_data = real_sessions is not None and len(real_sessions) > 0
    if used_real_data:
        real_df = _add_calendar_features(real_sessions.copy())[ALL_FEATURES + [TARGET]]
        # Enough real data -> weight it heavily by duplicating it against
        # a shrinking synthetic anchor set (keeps the model from
        # collapsing/overfitting on very few real rows while still
        # letting real behavior dominate once it's plentiful).
        n_real = len(real_df)
        anchor_n = max(40, 150 - n_real * 5)
        combined = pd.concat([seed_df.sample(n=min(anchor_n, len(seed_df)), random_state=1), real_df],
                              ignore_index=True)
    else:
        combined = seed_df

    metrics = cross_validate(combined)

    pipe = _build_pipeline()
    pipe.fit(combined[ALL_FEATURES], combined[TARGET])

    version = "real+bootstrap" if used_real_data else "bootstrap-only"
    joblib.dump({"pipeline": pipe, "version": version}, MODEL_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump({"version": version, "n_samples": len(combined), "metrics": metrics}, f, indent=2)

    return TrainResult(model_version=version, metrics=metrics, n_samples=len(combined), used_real_data=used_real_data)


def _load():
    if not os.path.exists(MODEL_PATH):
        train(None)
    return joblib.load(MODEL_PATH)


def predict_with_explanation(features: dict) -> Tuple[float, float, str, List[dict]]:
    """
    Returns (predicted_score, confidence, model_version, top_features)
    where top_features is a list of {feature, impact, direction} from SHAP,
    sorted by absolute impact, for the Explainable AI dashboard.
    """
    bundle = _load()
    pipe: Pipeline = bundle["pipeline"]
    version: str = bundle["version"]

    row = pd.DataFrame([features])[ALL_FEATURES]
    pred = float(pipe.predict(row)[0])
    pred = float(np.clip(pred, 0, 100))

    # SHAP on the fitted XGBoost step; explain in the transformed feature space
    preprocess = pipe.named_steps["preprocess"]
    xgb_model = pipe.named_steps["model"]
    transformed = preprocess.transform(row)
    feature_names = preprocess.get_feature_names_out()

    explainer = shap.TreeExplainer(xgb_model)
    shap_values = explainer.shap_values(transformed)[0]

    order = np.argsort(-np.abs(shap_values))[:6]
    top_features = [
        {
            "feature": _humanize_feature(feature_names[i]),
            "impact": round(float(shap_values[i]), 2),
            "direction": "increases" if shap_values[i] >= 0 else "decreases",
        }
        for i in order
    ]

    # Confidence heuristic: derived from CV RMSE relative to the score
    # range (0-100) — tighter CV error -> higher stated confidence.
    metrics = json.load(open(METRICS_PATH)) if os.path.exists(METRICS_PATH) else None
    rmse = metrics["metrics"]["rmse_mean"] if metrics else 10.0
    confidence = float(np.clip(1 - (rmse / 50), 0.3, 0.97))

    return pred, confidence, version, top_features


def _humanize_feature(raw: str) -> str:
    name = raw.split("__")[-1]
    mapping = {
        "self_reported_focus": "Focus level",
        "interruptions": "Interruptions",
        "duration_hours": "Session length",
        "start_hour": "Start time",
        "completed_tasks": "Tasks completed",
        "planned_tasks": "Tasks planned",
        "mood": "Mood",
        "day_of_week": "Day of week",
        "is_weekend": "Weekend",
    }
    for cat in CATEGORIES:
        if cat in name:
            return f"Task type: {cat}"
    return mapping.get(name, name)


def get_stored_metrics() -> dict:
    if os.path.exists(METRICS_PATH):
        return json.load(open(METRICS_PATH))
    return train(None).__dict__
