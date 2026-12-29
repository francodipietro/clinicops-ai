"""Point-in-time weekly specialty booking forecasts on synthetic data."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import PoissonRegressor

from clinicops.synthetic import SPECIALTIES, TIMEZONE

MODEL_VERSION = "1.0.0"
TRAIN_END = date(2024, 12, 8)
CAL_START, CAL_END = date(2024, 12, 16), date(2025, 3, 16)
TEST_START, TEST_END = date(2025, 3, 24), date(2025, 6, 29)


def issue_time(week: date) -> datetime:
    return datetime.combine(week - timedelta(days=7), time.min, TIMEZONE)


def label_time(week: date) -> datetime:
    """Latest daily noon snapshot needed to know the target week's full label."""
    return datetime.combine(week + timedelta(days=5), time(12), TIMEZONE)


def _complete_weeks(first: date, last: date) -> list[date]:
    monday = first + timedelta(days=(-first.weekday()) % 7)
    values = []
    while monday + timedelta(days=6) <= last:
        values.append(monday)
        monday += timedelta(days=7)
    return values


def weekly_rows(dataset: dict) -> pd.DataFrame:
    """Build labels and as-of features without exposing individual bookings."""
    cfg = dataset["metadata"]["config"]
    first, last = date.fromisoformat(cfg["start_date"]), date.fromisoformat(cfg["end_date"])
    weeks = _complete_weeks(first, last)
    sessions = pd.DataFrame(dataset["sessions"])
    appointments = pd.DataFrame(dataset["appointments"])
    counts: dict[tuple[date, str], int] = {}
    known: dict[tuple[date, str], int] = {}
    if not sessions.empty and not appointments.empty:
        joined = appointments.merge(
            sessions[["id", "specialty"]],
            left_on="session_id",
            right_on="id",
            suffixes=("", "_session"),
            validate="many_to_one",
        )
        local_start = pd.to_datetime(joined["start"], utc=True).dt.tz_convert(TIMEZONE)
        days = local_start.dt.date
        weeks_by_day = {d: d - timedelta(days=d.weekday()) for d in days.unique()}
        target_cutoffs = {
            d: datetime.combine(d - timedelta(days=1), time(12), TIMEZONE) for d in days.unique()
        }
        issues = {d: issue_time(weeks_by_day[d]) for d in days.unique()}
        created = pd.to_datetime(joined["created_at"], utc=True)
        outcome_at = pd.to_datetime(joined["outcome_at"], utc=True)
        cancellation = joined["outcome"].isin(["canceled", "rescheduled"])
        cutoff = pd.to_datetime(days.map(target_cutoffs), utc=True)
        issued = pd.to_datetime(days.map(issues), utc=True)
        target_active = (created <= cutoff) & ~(cancellation & (outcome_at <= cutoff))
        issue_active = (created <= issued) & ~(cancellation & (outcome_at <= issued))
        work = pd.DataFrame(
            {
                "week": days.map(weeks_by_day),
                "specialty": joined["specialty"],
                "target": target_active.astype(int),
                "issue": issue_active.astype(int),
            }
        )
        grouped = work.groupby(["week", "specialty"], sort=False)[["target", "issue"]].sum()
        counts = {key: int(value) for key, value in grouped["target"].items()}
        known = {key: int(value) for key, value in grouped["issue"].items()}
    week_set = set(weeks)
    rows = []
    for week in weeks:
        cutoff = issue_time(week)
        prior = [week - timedelta(days=7 * n) for n in (2, 3, 4, 5)]
        prior_valid = all(w in week_set and label_time(w) < cutoff for w in prior)
        for specialty in SPECIALTIES:
            history = [counts.get((w, specialty), 0) for w in prior] if prior_valid else []
            rows.append(
                {
                    "week": week,
                    "issue": cutoff,
                    "specialty": specialty,
                    "observed": counts.get((week, specialty), 0),
                    "booked_at_issue": known.get((week, specialty), 0),
                    "baseline": float(np.median(history)) if history else None,
                }
            )
    return pd.DataFrame(
        rows, columns=["week", "issue", "specialty", "observed", "booked_at_issue", "baseline"]
    )


def _features(frame: pd.DataFrame) -> np.ndarray:
    return np.column_stack(
        [frame["booked_at_issue"].to_numpy(dtype=float)]
        + [(frame["specialty"] == s).to_numpy(dtype=float) for s in SPECIALTIES]
    )


def _error_stats(frame: pd.DataFrame, column: str) -> dict:
    part = frame.dropna(subset=[column])
    if part.empty:
        return {"count": 0, "mae": None, "signed_error": None}
    errors = part[column] - part["observed"]
    return {
        "count": len(part),
        "mae": float(errors.abs().mean()),
        "signed_error": float(errors.mean()),
    }


def evaluate_weekly(dataset: dict) -> dict:
    """Run fixed chronological calibration and untouched-test evaluation."""
    frame = weekly_rows(dataset)
    config = {
        "baseline_weeks": 4,
        "minimum_training_weeks": 8,
        "minimum_calibration_weeks": 8,
        "poisson_alpha": 1.0,
        "poisson_max_iter": 1000,
        "model_random_seed": None,
        "numpy_version": np.__version__,
        "sklearn_version": sklearn.__version__,
        "nominal_coverage": 0.8,
        "train_target_end_inclusive": TRAIN_END.isoformat(),
        "calibration_target_start": CAL_START.isoformat(),
        "calibration_target_end_inclusive": CAL_END.isoformat(),
        "test_target_start": TEST_START.isoformat(),
        "test_target_end_inclusive": TEST_END.isoformat(),
        "excluded_target_weeks": ["2024-12-09", "2025-03-17"],
        "timezone": str(TIMEZONE),
    }
    if frame.empty:
        return {
            "dataset": dataset["metadata"],
            "model_version": MODEL_VERSION,
            "model_config": config,
            "selected_model": "baseline",
            "selection_count": 0,
            "selection_baseline_mae": None,
            "selection_alternative_mae": None,
            "rows": [],
            "evaluation": [],
        }
    # Training labels must be observable before the earliest calibration issue.
    train = frame[
        (frame["week"] + pd.Timedelta(days=6) <= TRAIN_END) & frame["baseline"].notna()
    ].copy()
    first_cal_issue = issue_time(CAL_START)
    train = train[train["week"].map(label_time) < first_cal_issue]
    train_counts = train.groupby("specialty").size().to_dict()
    fit = train[train["specialty"].map(train_counts).fillna(0) >= 8]
    frame["alternative"] = np.nan
    model = None
    if not fit.empty and float(fit["observed"].sum()) > 0:
        try:
            model = PoissonRegressor(alpha=1.0, max_iter=1000).fit(
                _features(fit), fit["observed"].to_numpy(dtype=float)
            )
        except ValueError:
            model = None
    if model is not None:
        eligible = frame["specialty"].map(train_counts).fillna(0) >= 8
        frame.loc[eligible, "alternative"] = model.predict(_features(frame.loc[eligible])).clip(
            min=0
        )
    calibration = frame[
        (frame["week"] >= CAL_START) & (frame["week"] + pd.Timedelta(days=6) <= CAL_END)
    ].copy()
    test = frame[
        (frame["week"] >= TEST_START) & (frame["week"] + pd.Timedelta(days=6) <= TEST_END)
    ].copy()
    # Ensure all selection labels exist by the first held-out forecast issue.
    calibration = calibration[calibration["week"].map(label_time) < issue_time(TEST_START)]
    matched = calibration.dropna(subset=["baseline", "alternative"])
    base_mae = (
        float((matched["baseline"] - matched["observed"]).abs().mean())
        if not matched.empty
        else None
    )
    alt_mae = (
        float((matched["alternative"] - matched["observed"]).abs().mean())
        if not matched.empty
        else None
    )
    selected = (
        "alternative"
        if base_mae is not None and alt_mae is not None and alt_mae < base_mae
        else "baseline"
    )
    for part in (calibration, test):
        part["prediction"] = part[selected]
        if selected == "alternative":
            part["prediction"] = part["prediction"].fillna(part["baseline"])
    residuals = {}
    calibration_counts = {}
    for specialty in SPECIALTIES:
        part = calibration[
            (calibration["specialty"] == specialty) & calibration["prediction"].notna()
        ]
        calibration_counts[specialty] = len(part)
        if len(part) >= 8:
            res = (part["observed"] - part["prediction"]).to_numpy(dtype=float)
            residuals[specialty] = np.quantile(res, [0.1, 0.9], method="linear")
    test["lower"] = np.nan
    test["upper"] = np.nan
    for specialty, (low, high) in residuals.items():
        mask = test["specialty"] == specialty
        test.loc[mask, "lower"] = (test.loc[mask, "prediction"] + low).clip(lower=0)
        test.loc[mask, "upper"] = (test.loc[mask, "prediction"] + high).clip(lower=0)
    results = []

    def value(record: dict, name: str) -> float | None:
        val = record[name]
        return None if pd.isna(val) else float(val)

    for record in test.to_dict(orient="records"):
        prediction, lower = value(record, "prediction"), value(record, "lower")
        fallback = (
            selected == "alternative" and pd.isna(record["alternative"]) and prediction is not None
        )
        results.append(
            {
                "week_start": record["week"].isoformat(),
                "week_end": (record["week"] + timedelta(days=6)).isoformat(),
                "issue": record["issue"].isoformat(),
                "specialty": record["specialty"],
                "booked_at_issue": int(record["booked_at_issue"]),
                "observed": int(record["observed"]),
                "baseline": value(record, "baseline"),
                "alternative": value(record, "alternative"),
                "prediction": prediction,
                "lower": lower,
                "upper": value(record, "upper"),
                "fallback": fallback,
                "reason": "insufficient_history" if prediction is None else None,
                "interval_reason": "insufficient_calibration"
                if prediction is not None and lower is None
                else None,
            }
        )
    summary = []
    for specialty in SPECIALTIES:
        part = test[test["specialty"] == specialty]
        intervals = part.dropna(subset=["prediction", "lower", "upper"])
        summary.append(
            {
                "specialty": specialty,
                "training_weeks": int(train_counts.get(specialty, 0)),
                "calibration_weeks": int(calibration_counts.get(specialty, 0)),
                "baseline": _error_stats(part, "baseline"),
                "alternative": _error_stats(part, "alternative"),
                "selected": _error_stats(part, "prediction"),
                "interval_count": len(intervals),
                "coverage": float(
                    (
                        (intervals["observed"] >= intervals["lower"])
                        & (intervals["observed"] <= intervals["upper"])
                    ).mean()
                )
                if not intervals.empty
                else None,
                "mean_width": float((intervals["upper"] - intervals["lower"]).mean())
                if not intervals.empty
                else None,
            }
        )
    return {
        "dataset": dataset["metadata"],
        "model_version": MODEL_VERSION,
        "model_config": config,
        "selected_model": selected,
        "selection_count": len(matched),
        "selection_baseline_mae": base_mae,
        "selection_alternative_mae": alt_mae,
        "rows": results,
        "evaluation": summary,
    }
