"""Point-in-time appointment cohorts for daily operational planning."""

from datetime import date, datetime, time, timedelta

from clinicops.synthetic import TIMEZONE


def noon_snapshot(dataset: dict, appointment_date: date) -> list[dict]:
    """Freeze eligible bookings using information known at preceding-day noon.

    The returned records deliberately omit eventual outcomes. Outcome evaluation
    must join them separately, after those outcomes have become observable.
    """
    cutoff = datetime.combine(appointment_date - timedelta(days=1), time(12), TIMEZONE)
    sessions = {session["id"]: session for session in dataset["sessions"]}
    rows = []
    for appointment in dataset["appointments"]:
        start = datetime.fromisoformat(appointment["start"])
        if start.astimezone(TIMEZONE).date() != appointment_date:
            continue
        created = datetime.fromisoformat(appointment["created_at"])
        if created > cutoff:
            continue
        if appointment["outcome"] in {"canceled", "rescheduled"}:
            outcome_at = datetime.fromisoformat(appointment["outcome_at"])
            if outcome_at <= cutoff:
                continue
        rows.append(
            {
                "appointment_id": appointment["id"],
                "specialty": sessions[appointment["session_id"]]["specialty"],
                "start": appointment["start"],
                "end": appointment["end"],
                "cutoff": cutoff.isoformat(),
            }
        )
    return rows
