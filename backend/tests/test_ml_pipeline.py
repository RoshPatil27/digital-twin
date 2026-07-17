"""
Focused unit tests for the ML core — the piece where correctness actually
matters most. Not exhaustive coverage of every endpoint; depth over
breadth, matching the rest of this project's scoping decisions.
"""
import pandas as pd
import pytest

from app.ml import productivity_model as pm
from app.ml import communication_analyzer as ca
from app.ml import recommender
from app.ml.seed_data import generate_seed_dataset, CATEGORIES


def test_seed_dataset_shape_and_ranges():
    df = generate_seed_dataset(n=100, seed=1)
    assert len(df) == 100
    assert set(df["task_category"].unique()) <= set(CATEGORIES)
    assert df["productivity_score"].between(0, 100).all()
    assert df["self_reported_focus"].between(1, 10).all()


def test_seed_dataset_deterministic_with_seed():
    a = generate_seed_dataset(n=50, seed=7)
    b = generate_seed_dataset(n=50, seed=7)
    pd.testing.assert_frame_equal(a, b)


def test_train_produces_reasonable_cv_metrics():
    result = pm.train(None)
    assert result.n_samples > 0
    assert result.metrics["rmse_mean"] < 20  # sanity bound, not a tight assertion
    assert result.metrics["r2_mean"] > 0.3


def test_predict_with_explanation_returns_valid_shape():
    pm.train(None)
    features = {
        "start_hour": 10.0, "duration_hours": 2.0, "planned_tasks": 4,
        "completed_tasks": 4, "self_reported_focus": 8, "interruptions": 0,
        "mood": 7, "day_of_week": 1, "is_weekend": 0, "task_category": "coding",
    }
    score, confidence, version, top_features = pm.predict_with_explanation(features)
    assert 0 <= score <= 100
    assert 0 <= confidence <= 1
    assert len(top_features) <= 6
    for f in top_features:
        assert "feature" in f and "impact" in f and "direction" in f


def test_higher_focus_predicts_higher_score():
    """Directionally: more focus, same everything else, should not predict lower."""
    pm.train(None)
    base = {
        "start_hour": 10.0, "duration_hours": 2.0, "planned_tasks": 4,
        "completed_tasks": 4, "interruptions": 2, "mood": 6,
        "day_of_week": 1, "is_weekend": 0, "task_category": "coding",
    }
    low_focus = {**base, "self_reported_focus": 2}
    high_focus = {**base, "self_reported_focus": 9}

    low_score, *_ = pm.predict_with_explanation(low_focus)
    high_score, *_ = pm.predict_with_explanation(high_focus)
    assert high_score >= low_score


def test_communication_analyzer_positive_vs_negative():
    positive = ca.analyze("This went great, I'm really happy with the result!")
    negative = ca.analyze("This was a disaster, I'm frustrated and upset.")
    assert positive["sentiment_compound"] > negative["sentiment_compound"]


def test_communication_analyzer_keywords_present():
    result = ca.analyze("The API integration and database migration went smoothly today.")
    assert "api" in result["top_keywords"] or "integration" in result["top_keywords"]


def test_recommender_handles_empty_history():
    recs = recommender.generate_recommendations(pd.DataFrame())
    assert len(recs) == 1
    assert recs[0]["category"] == "getting_started"


def test_recommender_surfaces_best_focus_window():
    rows = []
    for _ in range(6):
        rows.append({"start_hour": 9, "task_category": "coding", "planned_tasks": 3,
                      "completed_tasks": 3, "interruptions": 0, "productivity_score": 90})
    for _ in range(6):
        rows.append({"start_hour": 20, "task_category": "coding", "planned_tasks": 3,
                      "completed_tasks": 1, "interruptions": 5, "productivity_score": 30})
    df = pd.DataFrame(rows)
    recs = recommender.generate_recommendations(df)
    timing_recs = [r for r in recs if r["category"] == "timing"]
    assert len(timing_recs) == 1
    assert "08" in timing_recs[0]["text"]
