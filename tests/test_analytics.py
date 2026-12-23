from datetime import date

from clinicops.analytics import daily_metrics
from clinicops.synthetic import GenerationConfig, generate, validate


def test_attendance_and_capacity_hand_calculated():
    # spec001:R4, R5
    dataset = {
        "sessions": [
            {
                "id": "s1",
                "specialty": "Cardiology",
                "start": "2025-01-07T08:00:00-03:00",
                "end": "2025-01-07T09:00:00-03:00",
                "unavailable": False,
            },
            {
                "id": "s2",
                "specialty": "Cardiology",
                "start": "2025-01-07T08:00:00-03:00",
                "end": "2025-01-07T09:00:00-03:00",
                "unavailable": True,
            },
        ],
        "appointments": [
            {
                "id": "a",
                "session_id": "s1",
                "start": "2025-01-07T08:00:00-03:00",
                "end": "2025-01-07T08:30:00-03:00",
                "created_at": "2025-01-01T08:00:00-03:00",
                "outcome": "no_show",
                "outcome_at": "2025-01-07T08:00:00-03:00",
            },
            {
                "id": "b",
                "session_id": "s1",
                "start": "2025-01-07T08:30:00-03:00",
                "end": "2025-01-07T09:00:00-03:00",
                "created_at": "2025-01-01T08:00:00-03:00",
                "outcome": "canceled",
                "outcome_at": "2025-01-06T13:00:00-03:00",
            },
        ],
    }
    row = daily_metrics(dataset).iloc[0]
    assert row["booked"] == 2
    assert row["no_show"] == 1 and row["canceled"] == 1
    assert row["no_show_rate"] == 0.5
    assert row["capacity_minutes"] == 60 and row["booked_minutes"] == 60
    assert row["utilization"] == 1
    dataset["sessions"][0]["unavailable"] = True
    dataset["appointments"] = []
    assert daily_metrics(dataset).iloc[0]["capacity_minutes"] == 0


def test_rescheduled_records_reference_original():
    # spec001:R1, R2
    dataset = generate(
        GenerationConfig(
            start_date=date(2025, 1, 1), end_date=date(2025, 2, 1), reschedule_probability=0.8
        )
    )
    validate(dataset)
    rescheduled = [a for a in dataset["appointments"] if a["outcome"] == "rescheduled"]
    replacements = [a for a in dataset["appointments"] if "rescheduled_from" in a]
    assert len(rescheduled) == len(replacements) > 0


def test_capacity_zero_has_unavailable_utilization():
    # spec001:R5
    dataset = {
        "sessions": [
            {
                "id": "s",
                "specialty": "Cardiology",
                "start": "2025-01-07T08:00:00-03:00",
                "end": "2025-01-07T09:00:00-03:00",
                "unavailable": True,
            }
        ],
        "appointments": [],
    }
    assert (
        daily_metrics(dataset).iloc[0]["utilization"]
        != daily_metrics(dataset).iloc[0]["utilization"]
    )


def test_unresolved_outcome_is_not_in_historical_rate_denominator():
    # spec001:R4
    from datetime import date

    from clinicops.synthetic import GenerationConfig, generate

    dataset = generate(GenerationConfig(start_date=date(2025, 1, 6), end_date=date(2025, 1, 6)))
    appointment = dataset["appointments"][0]
    appointment["outcome"] = "unresolved"
    appointment["outcome_at"] = None
    validate(dataset)
    metrics = daily_metrics(dataset)
    session = next(s for s in dataset["sessions"] if s["id"] == appointment["session_id"])
    row = metrics[metrics["specialty"] == session["specialty"]].iloc[0]
    assert row["unresolved"] == 1
    assert row["no_show_rate"] == row["no_show"] / (row["booked"] - 1)
