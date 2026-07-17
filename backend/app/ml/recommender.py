"""
AI Recommendation System.

For a single-user "digital twin," classic collaborative filtering (which
needs many users' overlapping behavior) doesn't apply — there is no
cohort to collaborate across. What's honest and useful here is a
content-based system: use the user's OWN historical sessions, grouped by
context (hour-of-day, task category, day of week), and surface the
patterns with the strongest statistical support. This is intentionally
transparent — every recommendation carries a `reason` string built
directly from the aggregation that produced it, feeding the Explainable
AI requirement rather than working against it.
"""
from typing import List
import pandas as pd


def _best_focus_window(df: pd.DataFrame) -> dict | None:
    if len(df) < 5:
        return None
    df = df.copy()
    df["hour_bucket"] = (df["start_hour"] // 2 * 2).astype(int)
    grouped = df.groupby("hour_bucket")["productivity_score"].agg(["mean", "count"])
    grouped = grouped[grouped["count"] >= 2]
    if grouped.empty:
        return None
    best = grouped["mean"].idxmax()
    return {
        "hour_bucket": int(best),
        "mean_score": round(float(grouped.loc[best, "mean"]), 1),
        "n": int(grouped.loc[best, "count"]),
    }


def _interruption_effect(df: pd.DataFrame) -> dict | None:
    if len(df) < 6:
        return None
    corr = df["interruptions"].corr(df["productivity_score"])
    if pd.isna(corr):
        return None
    return {"correlation": round(float(corr), 2)}


def _best_category(df: pd.DataFrame) -> dict | None:
    if len(df) < 5:
        return None
    grouped = df.groupby("task_category")["productivity_score"].agg(["mean", "count"])
    grouped = grouped[grouped["count"] >= 2]
    if grouped.empty:
        return None
    best = grouped["mean"].idxmax()
    return {"category": best, "mean_score": round(float(grouped.loc[best, "mean"]), 1)}


def _completion_pressure(df: pd.DataFrame) -> dict | None:
    if len(df) < 5:
        return None
    df = df.copy()
    df["overplanned"] = df["planned_tasks"] > (df["completed_tasks"] + 1)
    if df["overplanned"].sum() < 3:
        return None
    avg_score_overplanned = df[df["overplanned"]]["productivity_score"].mean()
    avg_score_rest = df[~df["overplanned"]]["productivity_score"].mean()
    if pd.isna(avg_score_rest) or avg_score_overplanned >= avg_score_rest:
        return None
    return {
        "overplanned_avg": round(float(avg_score_overplanned), 1),
        "rest_avg": round(float(avg_score_rest), 1),
    }


def generate_recommendations(sessions_df: pd.DataFrame) -> List[dict]:
    if sessions_df.empty:
        return [{
            "category": "getting_started",
            "text": "Log a few work sessions to unlock personalized recommendations.",
            "reason": "No session history yet — recommendations need at least 5 logged sessions per pattern.",
        }]

    recs: List[dict] = []

    window = _best_focus_window(sessions_df)
    if window:
        start = window["hour_bucket"]
        recs.append({
            "category": "timing",
            "text": f"Try protecting {start:02d}:00–{start+2:02d}:00 for your most important work.",
            "reason": f"Sessions starting in this window average {window['mean_score']}/100 productivity across {window['n']} logs — your highest of any window.",
        })

    interruption = _interruption_effect(sessions_df)
    if interruption and interruption["correlation"] < -0.25:
        recs.append({
            "category": "break_schedule",
            "text": "Consider a 'do not disturb' block or notifications-off period during deep work.",
            "reason": f"Interruptions correlate with lower productivity in your logs (r = {interruption['correlation']}).",
        })

    category = _best_category(sessions_df)
    if category:
        recs.append({
            "category": "prioritization",
            "text": f"When possible, front-load '{category['category']}' work earlier in your day.",
            "reason": f"'{category['category']}' sessions average {category['mean_score']}/100 — your best-performing task category.",
        })

    pressure = _completion_pressure(sessions_df)
    if pressure:
        recs.append({
            "category": "prioritization",
            "text": "Try planning fewer tasks per session — a tighter, achievable list.",
            "reason": (
                f"Sessions where you planned noticeably more tasks than you completed average "
                f"{pressure['overplanned_avg']}/100, vs {pressure['rest_avg']}/100 otherwise."
            ),
        })

    if not recs:
        recs.append({
            "category": "learning",
            "text": "Keep logging sessions — a few more will reveal your personal focus patterns.",
            "reason": "Not enough variation yet in your logged sessions to detect a statistically reliable pattern.",
        })

    return recs
