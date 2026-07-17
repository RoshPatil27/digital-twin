"""
Cold-start bootstrap dataset.

A brand-new Digital Twin has zero logged history, and you can't train a
meaningful supervised model on zero rows. Rather than pretending this
problem away, we generate a synthetic dataset built from a believable,
documented generative process (grounded in common productivity-research
findings: focus level and interruption count are the strongest drivers,
completion rate matters, time-of-day has a mild circadian effect).

This model trains on the synthetic set first so the app is usable on day
one. As the user logs real `WorkSession`s, `productivity_model.retrain()`
blends in real data and, once `MIN_REAL_SAMPLES_TO_RETRAIN` real rows
exist, retrains primarily on real data. This is disclosed to the user in
the dashboard (`is_bootstrap` flag on predictions) — nothing here is
presented as "learned from you" until it actually is.
"""
import numpy as np
import pandas as pd

CATEGORIES = ["coding", "meetings", "learning", "writing", "admin", "design"]

_CATEGORY_BASE_EFFECT = {
    "coding": 6, "meetings": -4, "learning": 3,
    "writing": 2, "admin": -6, "design": 3,
}


def _circadian_bonus(start_hour: float) -> float:
    """Mild bump for late-morning / mid-afternoon focus windows."""
    morning_peak = np.exp(-((start_hour - 10.0) ** 2) / (2 * 2.5 ** 2))
    afternoon_peak = np.exp(-((start_hour - 15.5) ** 2) / (2 * 2.0 ** 2))
    return 8 * max(morning_peak, afternoon_peak)


def generate_seed_dataset(n: int = 400, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    rows = []
    for _ in range(n):
        start_hour = rng.uniform(6, 22)
        duration = rng.gamma(shape=2.2, scale=1.1)
        duration = float(np.clip(duration, 0.5, 8))
        category = rng.choice(CATEGORIES)
        planned = rng.integers(1, 8)
        completion_rate = np.clip(rng.beta(3, 1.5), 0, 1)
        completed = int(round(planned * completion_rate))
        focus = int(np.clip(rng.normal(6.2, 1.8), 1, 10))
        interruptions = int(np.clip(rng.poisson(2.2), 0, 15))
        mood = int(np.clip(rng.normal(6.5, 1.7), 1, 10))
        day_of_week = int(rng.integers(0, 7))
        is_weekend = int(day_of_week >= 5)

        score = (
            42
            + focus * 3.6
            + completion_rate * 28
            - interruptions * 2.3
            + (mood - 5) * 1.8
            + _circadian_bonus(start_hour)
            + _CATEGORY_BASE_EFFECT[category]
            - is_weekend * 4.5
            + rng.normal(0, 5.0)  # irreducible noise
        )
        score = float(np.clip(score, 0, 100))

        rows.append({
            "start_hour": start_hour,
            "duration_hours": duration,
            "task_category": category,
            "planned_tasks": planned,
            "completed_tasks": completed,
            "self_reported_focus": focus,
            "interruptions": interruptions,
            "mood": mood,
            "day_of_week": day_of_week,
            "is_weekend": is_weekend,
            "productivity_score": score,
        })

    return pd.DataFrame(rows)
