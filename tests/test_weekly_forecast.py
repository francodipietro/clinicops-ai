"""spec006: point-in-time booking forecasts and chronological validation."""

from copy import deepcopy
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from clinicops.api import app
from clinicops.synthetic import GenerationConfig, generate
from clinicops.weekly_forecast import (
    CAL_END,
    CAL_START,
    TEST_START,
    _complete_weeks,
    evaluate_weekly,
    issue_time,
    label_time,
    weekly_rows,
)


def fixture_data():
    day = "2025-04-08"
    session = {"id": "s", "specialty": "Cardiology"}

    def booking(i, created, outcome="attended", outcome_at="2025-04-08T10:00:00-03:00"):
        return {
            "id": str(i),
            "session_id": "s",
            "start": f"{day}T10:00:00-03:00",
            "created_at": created,
            "outcome": outcome,
            "outcome_at": outcome_at,
        }

    return {
        "metadata": {
            "origin": "synthetic",
            "generator_version": "fixture",
            "config": {"start_date": "2025-03-03", "end_date": "2025-04-13", "seed": 1},
        },
        "sessions": [session],
        "appointments": [
            booking(1, "2025-03-31T00:00:00-03:00"),
            booking(2, "2025-03-31T00:00:01-03:00"),
            booking(3, "2025-03-30T00:00:00-03:00", "canceled", "2025-04-07T12:00:00-03:00"),
            booking(4, "2025-03-30T00:00:00-03:00", "canceled", "2025-04-07T12:00:01-03:00"),
            booking(5, "2025-03-30T00:00:00-03:00", "canceled", "2025-03-31T00:00:00-03:00"),
            booking(6, "2025-03-30T00:00:00-03:00", "rescheduled", "2025-03-31T00:00:01-03:00"),
            booking(7, "2025-03-31T00:00:01-03:00"),
        ],
    }


def get_row(dataset, week="2025-04-07", specialty="Cardiology"):
    rows = weekly_rows(dataset)
    return rows[(rows["week"] == date.fromisoformat(week)) & (rows["specialty"] == specialty)].iloc[
        0
    ]


def test_weekly_booking_target():
    # spec006:R1 — inclusive creation and cancellation cutoffs; zero-activity specialties.
    data = fixture_data()
    row = get_row(data)
    assert row["issue"].isoformat() == "2025-03-31T00:00:00-03:00"
    assert row["observed"] == 4
    assert row["booked_at_issue"] == 4
    assert get_row(data, specialty="Pediatrics")["observed"] == 0
    assert _complete_weeks(date(2025, 3, 3), date(2025, 3, 15)) == [date(2025, 3, 3)]


def test_booking_forecast_asof():
    # spec006:R2 — future outcome and creation events cannot alter issue-time features.
    original = fixture_data()
    modified = deepcopy(original)
    # Late cancellation becomes a later no-show; both are unknown at issue.
    modified["appointments"][3]["outcome"] = "no_show"
    modified["appointments"][3]["outcome_at"] = "2025-04-08T10:00:00-03:00"
    modified["appointments"].append(
        {
            "id": "future",
            "session_id": "s",
            "start": "2025-04-09T10:00:00-03:00",
            "created_at": "2025-04-01T00:00:00-03:00",
            "outcome": "attended",
            "outcome_at": "2025-04-09T10:00:00-03:00",
        }
    )
    assert get_row(original)["booked_at_issue"] == get_row(modified)["booked_at_issue"]
    full = generate(GenerationConfig(seed=42))
    before = evaluate_weekly(full)
    altered = deepcopy(full)
    issue = issue_time(TEST_START)
    for appointment in altered["appointments"]:
        start = datetime.fromisoformat(appointment["start"])
        if TEST_START <= start.date() <= TEST_START + timedelta(days=6):
            appointment["outcome"] = "canceled"
            appointment["outcome_at"] = (issue + timedelta(days=2)).isoformat()
    for session in altered["sessions"]:
        session["unavailable"] = not session["unavailable"]
    after = evaluate_weekly(altered)
    assert before["selected_model"] == after["selected_model"]
    assert before["selection_baseline_mae"] == after["selection_baseline_mae"]
    assert before["selection_alternative_mae"] == after["selection_alternative_mae"]
    keys = ("booked_at_issue", "baseline", "alternative", "prediction", "lower", "upper")
    first = [r for r in before["rows"] if r["week_start"] == TEST_START.isoformat()]
    second = [r for r in after["rows"] if r["week_start"] == TEST_START.isoformat()]
    assert [[r[k] for k in keys] for r in first] == [[r[k] for k in keys] for r in second]


def test_forecast_baselines():
    # spec006:R3 — four prior complete in-range weeks, no invented outside data.
    data = fixture_data()
    row = get_row(data)
    assert row["baseline"] == 0
    early = get_row(data, week="2025-03-03")
    assert np.isnan(early["baseline"])
    assert label_time(date(2025, 3, 17)) < issue_time(date(2025, 3, 31))
    no_bookings = evaluate_weekly(generate(GenerationConfig(seed=1, booking_probability=0)))
    assert no_bookings["selected_model"] == "baseline"
    assert no_bookings["selection_count"] == 0
    assert all(row["prediction"] == 0 for row in no_bookings["rows"])
    assert all(row["alternative"] is None for row in no_bookings["rows"])


def test_temporal_forecast_evaluation():
    # spec006:R4 — temporal gaps, selection before test and split sample sizes.
    data = generate(GenerationConfig(seed=42))
    result = evaluate_weekly(data)
    assert result["selection_count"] == 52
    assert len(result["rows"]) == 56
    assert {r["week_start"] for r in result["rows"]} >= {"2025-03-24", "2025-06-23"}
    assert all(r["week_start"] not in {"2024-12-09", "2025-03-17"} for r in result["rows"])
    assert label_time(CAL_END - timedelta(days=6)) < issue_time(TEST_START)
    assert label_time(date(2024, 12, 2)) < issue_time(CAL_START)
    assert all(row["selected"]["count"] == 14 for row in result["evaluation"])
    assert result["selected_model"] in {"baseline", "alternative"}


def test_booking_forecast_intervals(monkeypatch):
    # spec006:R5 — bounds/coverage from calibration and no target outcome dependence.
    result = evaluate_weekly(generate(GenerationConfig(seed=42)))
    assert result["model_config"]["nominal_coverage"] == 0.8
    for row in result["rows"]:
        assert 0 <= row["lower"] <= row["upper"]
    for item in result["evaluation"]:
        assert item["calibration_weeks"] >= 8 and item["interval_count"] == 14
        assert 0 <= item["coverage"] <= 1 and item["mean_width"] >= 0
    # Sparse data never invents estimates or intervals.
    empty = fixture_data()
    result = evaluate_weekly(empty)
    assert result["selection_count"] == 0
    assert all(row["lower"] is None and row["upper"] is None for row in result["rows"])
    assert any(row["prediction"] is None for row in result["rows"])
    # Seven calibration examples may select a candidate but must never produce an interval.
    train_weeks = pd.date_range("2024-09-02", periods=8, freq="W-MON").date
    cal_weeks = pd.date_range("2024-12-16", periods=7, freq="W-MON").date
    rows = []
    for week in [*train_weeks, *cal_weeks, TEST_START]:
        rows.append(
            {
                "week": week,
                "issue": issue_time(week),
                "specialty": "Cardiology",
                "observed": 10,
                "booked_at_issue": 8,
                "baseline": 10.0,
            }
        )
    monkeypatch.setattr("clinicops.weekly_forecast.weekly_rows", lambda _: pd.DataFrame(rows))
    sparse = evaluate_weekly(fixture_data())
    assert sparse["rows"][0]["prediction"] is not None
    assert sparse["rows"][0]["lower"] is None
    assert sparse["rows"][0]["interval_reason"] == "insufficient_calibration"


def test_booking_forecast_reproducibility():
    # spec006:R7 — deterministic model selection and output for the same dataset.
    data = generate(GenerationConfig(seed=42))
    assert evaluate_weekly(data) == evaluate_weekly(data)


def test_booking_forecast_api(monkeypatch):
    # spec006:R6,R7 — bounded API contract, provenance, invalid input and no patient rows.
    from fastapi.testclient import TestClient

    dataset = generate(GenerationConfig(seed=42))
    dataset["metadata"]["dataset_id"] = "00000000-0000-0000-0000-000000000042"
    monkeypatch.setattr("clinicops.api._dataset", lambda _: dataset)
    client = TestClient(app)
    path = "/api/v1/datasets/00000000-0000-0000-0000-000000000042/weekly-booking-forecasts"
    response = client.get(path)
    assert response.status_code == 200
    data = response.json()
    assert data["dataset"]["origin"] == "synthetic" and data["dataset"]["config"]["seed"] == 42
    assert data["selected_model"] in {"baseline", "alternative"} and len(data["rows"]) == 56
    assert "appointment_id" not in response.text and "professional_id" not in response.text
    assert data["rows"][0]["prediction"] == pytest.approx(
        evaluate_weekly(dataset)["rows"][0]["prediction"]
    )
    assert client.get(path, params={"sql": "select"}).status_code == 422
    assert client.get("/api/v1/datasets/not-a-uuid/weekly-booking-forecasts").status_code == 422
    assert (
        path.replace("00000000-0000-0000-0000-000000000042", "{dataset_id}")
        in client.get("/openapi.json").json()["paths"]
    )
