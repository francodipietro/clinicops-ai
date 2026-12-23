"""Chronological aggregate count forecasting for synthetic specialty-day cohorts."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error


@dataclass
class Evaluation:
    predictions: pd.DataFrame
    summary: pd.DataFrame
    selected_model: str
    training_end: str
    calibration_end: str


def _features(frame: pd.DataFrame, specialties: list[str]) -> pd.DataFrame:
    dates = pd.to_datetime(frame["date"])
    columns = {
        "booked": frame["booked"].to_numpy(),
        "weekday": dates.map(lambda value: value.weekday()).to_numpy(),
        "month": dates.dt.month.to_numpy(),
    }
    for specialty in specialties:
        columns[f"specialty_{specialty}"] = (frame["specialty"] == specialty).astype(int).to_numpy()
    return pd.DataFrame(columns)


def evaluate(metrics: pd.DataFrame, *, test_end_override: pd.Timestamp | None = None) -> Evaluation:
    """Fit on months 1–12, select/calibrate on 13–15, report months 16–18."""
    frame = metrics.loc[(metrics["booked"] > 0) & (metrics.get("unresolved", 0) == 0)].copy()
    frame["date"] = pd.to_datetime(frame["date"])
    if frame.empty:
        raise ValueError("No eligible specialty-days")
    start = frame["date"].min().to_period("M").to_timestamp()
    training_end = start + pd.DateOffset(months=12)
    calibration_end = start + pd.DateOffset(months=15)
    test_end = (
        test_end_override if test_end_override is not None else start + pd.DateOffset(months=18)
    )
    training = frame[frame["date"] < training_end].copy()
    calibration = frame[(frame["date"] >= training_end) & (frame["date"] < calibration_end)].copy()
    test = frame[(frame["date"] >= calibration_end) & (frame["date"] < test_end)].copy()
    if training.empty or calibration.empty or test.empty:
        raise ValueError("Need eligible observations in all three chronological periods")
    specialties = sorted(training["specialty"].unique())
    counts = training.groupby("specialty").size()
    totals = training.groupby("specialty")[["no_show", "booked"]].sum()
    rates = (totals["no_show"] + 1) / (totals["booked"] + 2)
    model = PoissonRegressor(alpha=1.0, max_iter=1000).fit(
        _features(training, specialties), training["no_show"]
    )

    def predict(part: pd.DataFrame) -> pd.DataFrame:
        out = part.copy()
        out["baseline"] = (out["booked"] * out["specialty"].map(rates)).clip(
            lower=0, upper=out["booked"]
        )
        out["alternative"] = np.clip(
            model.predict(_features(out, specialties)), 0, out["booked"].to_numpy()
        )
        out.loc[out["specialty"].map(counts).fillna(0) < 30, ["baseline", "alternative"]] = np.nan
        return out

    calibration, test = predict(calibration), predict(test)
    eligible = calibration.dropna(subset=["baseline", "alternative"])
    if eligible.empty:
        raise ValueError("Insufficient training history for model selection")
    selected = (
        "alternative"
        if mean_absolute_error(eligible["no_show"], eligible["alternative"])
        < mean_absolute_error(eligible["no_show"], eligible["baseline"])
        else "baseline"
    )
    calibration["residual"] = calibration["no_show"] - calibration[selected]
    test["prediction"] = test[selected]
    test["lower"] = np.nan
    test["upper"] = np.nan
    for specialty, group in calibration.dropna(subset=["residual"]).groupby("specialty"):
        if len(group) < 30:
            continue
        low, high = group["residual"].quantile([0.1, 0.9])
        mask = test["specialty"] == specialty
        test.loc[mask, "lower"] = (test.loc[mask, "prediction"] + low).clip(
            lower=0, upper=test.loc[mask, "booked"]
        )
        test.loc[mask, "upper"] = (test.loc[mask, "prediction"] + high).clip(
            lower=0, upper=test.loc[mask, "booked"]
        )
    rows = []
    for specialty, group in test.groupby("specialty"):
        valid = group.dropna(subset=["prediction"])
        intervals = valid.dropna(subset=["lower", "upper"])
        rows.append(
            {
                "specialty": specialty,
                "specialty_days": len(group),
                "bookings": int(group["booked"].sum()),
                "baseline_mae": mean_absolute_error(valid["no_show"], valid["baseline"])
                if len(valid)
                else np.nan,
                "alternative_mae": mean_absolute_error(valid["no_show"], valid["alternative"])
                if len(valid)
                else np.nan,
                "signed_error": (valid["prediction"] - valid["no_show"]).mean(),
                "interval_days": len(intervals),
                "coverage": (
                    (intervals["no_show"] >= intervals["lower"])
                    & (intervals["no_show"] <= intervals["upper"])
                ).mean(),
                "interval_width": (intervals["upper"] - intervals["lower"]).mean(),
                "canceled": int(group["canceled"].sum()),
                "rescheduled": int(group["rescheduled"].sum()),
            }
        )
    return Evaluation(
        test,
        pd.DataFrame(rows),
        selected,
        training_end.date().isoformat(),
        calibration_end.date().isoformat(),
    )


def forecast_for_date(metrics: pd.DataFrame, target_date) -> pd.DataFrame:
    """Forecast a snapshot using historical outcomes only, including unresolved target bookings.

    The target must follow the initial 12-month training and 3-month calibration
    periods. Its final outcomes are neither read for selection nor returned.
    """
    target = pd.Timestamp(target_date).normalize()
    frame = metrics.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    if frame.empty:
        raise ValueError("No historical data")
    start = frame["date"].min().to_period("M").to_timestamp()
    calibration_end = start + pd.DateOffset(months=15)
    if target < calibration_end:
        raise ValueError("Forecast date must follow the initial training and calibration periods")
    target_rows = frame[frame["date"] == target].copy()
    if target_rows.empty:
        return pd.DataFrame(columns=["date", "specialty", "booked", "prediction", "lower", "upper"])
    # Mask all target outcomes, including unresolved counts, before model fitting.
    for column in ("no_show", "canceled", "rescheduled", "unresolved"):
        target_rows[column] = 0
    history = frame[frame["date"] < calibration_end]
    work = pd.concat([history, target_rows], ignore_index=True)
    result = evaluate(work, test_end_override=target + pd.Timedelta(days=1))
    return result.predictions[["date", "specialty", "booked", "prediction", "lower", "upper"]]
