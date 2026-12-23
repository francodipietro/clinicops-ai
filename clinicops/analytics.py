"""Deterministic specialty-day metrics derived from frozen appointment cohorts."""

import pandas as pd

from clinicops.synthetic import TIMEZONE


def daily_metrics(dataset: dict) -> pd.DataFrame:
    """Compute noon-cohort outcomes and assigned capacity by specialty and day."""
    sessions = pd.DataFrame(dataset["sessions"])
    appointments = pd.DataFrame(dataset["appointments"])
    if sessions.empty:
        return pd.DataFrame()
    sessions["date"] = pd.to_datetime(sessions["start"], utc=True).dt.tz_convert(TIMEZONE).dt.date
    sessions["capacity_minutes"] = (~sessions["unavailable"]).astype(int) * (
        (
            pd.to_datetime(sessions["end"], utc=True) - pd.to_datetime(sessions["start"], utc=True)
        ).dt.total_seconds()
        / 60
    )
    capacity = sessions.groupby(["date", "specialty"], as_index=False)["capacity_minutes"].sum()
    if appointments.empty:
        for col in (
            "booked",
            "attended",
            "no_show",
            "canceled",
            "rescheduled",
            "unresolved",
            "booked_minutes",
        ):
            capacity[col] = 0
        capacity["utilization"] = capacity["booked_minutes"].div(
            capacity["capacity_minutes"].where(capacity["capacity_minutes"] > 0)
        )
        for status in ("attended", "no_show", "canceled", "rescheduled"):
            capacity[f"{status}_rate"] = float("nan")
        return capacity
    frame = appointments.merge(
        sessions[["id", "specialty"]],
        left_on="session_id",
        right_on="id",
        suffixes=("", "_session"),
        validate="many_to_one",
    )
    start = pd.to_datetime(frame["start"], utc=True).dt.tz_convert(TIMEZONE)
    frame["date"] = start.dt.date
    cutoff = start.dt.normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=12)
    created = pd.to_datetime(frame["created_at"], utc=True).dt.tz_convert(TIMEZONE)
    outcome = pd.to_datetime(frame["outcome_at"], utc=True).dt.tz_convert(TIMEZONE)
    active = (created <= cutoff) & ~(
        frame["outcome"].isin(["canceled", "rescheduled"]) & (outcome <= cutoff)
    )
    frame = frame[active].copy()
    frame["booked_minutes"] = (
        pd.to_datetime(frame["end"], utc=True) - pd.to_datetime(frame["start"], utc=True)
    ).dt.total_seconds() / 60
    for status in ("attended", "no_show", "canceled", "rescheduled", "unresolved"):
        frame[status] = (frame["outcome"] == status).astype(int)
    grouped = frame.groupby(["date", "specialty"], as_index=False).agg(
        booked=("id", "size"),
        booked_minutes=("booked_minutes", "sum"),
        attended=("attended", "sum"),
        no_show=("no_show", "sum"),
        canceled=("canceled", "sum"),
        rescheduled=("rescheduled", "sum"),
        unresolved=("unresolved", "sum"),
    )
    result = capacity.merge(grouped, on=["date", "specialty"], how="left").fillna(0)
    result["utilization"] = result["booked_minutes"].div(
        result["capacity_minutes"].where(result["capacity_minutes"] > 0)
    )
    resolved = result["booked"] - result["unresolved"]
    for status in ("attended", "no_show", "canceled", "rescheduled"):
        result[f"{status}_rate"] = result[status].div(resolved.where(resolved > 0))
    return result
