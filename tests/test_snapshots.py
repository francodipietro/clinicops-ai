from copy import deepcopy
from datetime import date

from clinicops.snapshots import noon_snapshot


def test_noon_snapshot_freezes_bookings_and_excludes_future_outcome():
    # spec001:R6, R7
    dataset = {
        "sessions": [{"id": "s", "specialty": "Cardiology"}],
        "appointments": [
            {
                "id": "a",
                "session_id": "s",
                "start": "2025-01-07T09:00:00-03:00",
                "end": "2025-01-07T09:30:00-03:00",
                "created_at": "2025-01-01T09:00:00-03:00",
                "outcome": "canceled",
                "outcome_at": "2025-01-06T13:00:00-03:00",
            },
            {
                "id": "b",
                "session_id": "s",
                "start": "2025-01-07T10:00:00-03:00",
                "end": "2025-01-07T10:30:00-03:00",
                "created_at": "2025-01-01T09:00:00-03:00",
                "outcome": "canceled",
                "outcome_at": "2025-01-06T12:00:00-03:00",
            },
            {
                "id": "c",
                "session_id": "s",
                "start": "2025-01-07T11:00:00-03:00",
                "end": "2025-01-07T11:30:00-03:00",
                "created_at": "2025-01-06T12:01:00-03:00",
                "outcome": "attended",
                "outcome_at": "2025-01-07T11:00:00-03:00",
            },
        ],
    }
    result = noon_snapshot(dataset, date(2025, 1, 7))
    assert [r["appointment_id"] for r in result] == ["a"]
    assert "outcome" not in result[0]
    changed = deepcopy(dataset)
    changed["appointments"][0]["outcome"] = "no_show"
    changed["appointments"][0]["outcome_at"] = "2025-01-07T09:00:00-03:00"
    assert noon_snapshot(changed, date(2025, 1, 7)) == result


def test_unresolved_booking_is_visible_without_outcome():
    # spec001:R7
    dataset = {
        "sessions": [{"id": "s", "specialty": "Cardiology"}],
        "appointments": [
            {
                "id": "a",
                "session_id": "s",
                "start": "2025-01-07T09:00:00-03:00",
                "end": "2025-01-07T09:30:00-03:00",
                "created_at": "2025-01-01T09:00:00-03:00",
                "outcome": "unresolved",
                "outcome_at": None,
            }
        ],
    }
    result = noon_snapshot(dataset, date(2025, 1, 7))
    assert len(result) == 1
    assert "outcome" not in result[0]
