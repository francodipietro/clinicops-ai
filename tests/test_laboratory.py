"""spec004: deterministic verification and paired simulation behavior."""

from fastapi.testclient import TestClient

from clinicops.api import app
from clinicops.laboratory import (
    HOUR,
    OPEN,
    Arrival,
    LabConfig,
    _metrics,
    compare,
    peak_window,
    simulate_day,
)


def test_lab_reproducibility():
    # spec004:R1,R5
    cfg = LabConfig(seed=5, days=5, replications=3)
    first = compare(cfg)
    assert first == compare(cfg)
    assert first != compare(LabConfig(seed=6, days=5, replications=3))
    assert first["history_end_exclusive"] == cfg.start_date.isoformat()
    assert first["metrics"]["completed"]["difference"]["mean"] == 0


def test_lab_queue_policy():
    # spec004:R2: both regular positions occupied; priority is evaluated when one frees.
    arrivals = [
        Arrival(0, OPEN, None, 1200),
        Arrival(1, OPEN, None, 1200),
        Arrival(2, OPEN + 60, None, 60),
        Arrival(3, OPEN + 120, OPEN + 600, 60),
        Arrival(4, OPEN + 900, OPEN, 60),
        Arrival(5, OPEN + 901, OPEN, 60),
    ]
    events = simulate_day(arrivals)["events"]
    assert [e["sequence"] for e in events] == [0, 1, 3, 4, 2, 5]
    assert events[2]["start"] == OPEN + 1200
    assert Arrival(1, OPEN, OPEN + 300, 60).priority(OPEN + 299) == 1
    assert Arrival(1, OPEN, OPEN + 300, 60).priority(OPEN + 300) == 0
    assert Arrival(1, OPEN + 900, OPEN, 60).priority(OPEN + 900) == 0
    assert Arrival(1, OPEN + 901, OPEN, 60).priority(OPEN + 901) == 1
    last = 16 * HOUR
    overtime = simulate_day([Arrival(0, last - 60, None, 180), Arrival(1, last, None, 60)])
    assert overtime["completed"] == 1
    assert overtime["overtime_hours"] == 240 / HOUR


def test_lab_wait_metrics():
    # spec004:R3
    day = simulate_day(
        [Arrival(0, OPEN, None, 600), Arrival(1, OPEN, None, 600), Arrival(2, OPEN + 60, OPEN, 60)]
    )
    result = _metrics([day])
    assert result["appointments_count"] == 1
    assert result["appointments_median"] == 9
    assert result["appointments_p90"] == 9
    assert result["walkins_median"] == 0
    assert _metrics([])["appointments_p90"] is None


def test_lab_scenario_feasibility():
    # spec004:R4
    history = [[Arrival(0, 9 * HOUR, None, 60), Arrival(1, 10 * HOUR, None, 60)]]
    assert peak_window(history) == (9 * HOUR, 11 * HOUR)
    assert peak_window([]) == (OPEN, OPEN + 2 * HOUR)
    disabled = compare(LabConfig(days=1, replications=1, qualified=False))
    assert disabled["feasible"] is False
    assert disabled["metrics"]["administrative_hours_lost"]["alternative"]["mean"] is None
    assert not compare(LabConfig(days=1, replications=1, available=False))["feasible"]
    day = simulate_day(
        [Arrival(0, OPEN, None, 1200), Arrival(1, OPEN, None, 1200), Arrival(2, OPEN, None, 30)],
        (OPEN, OPEN + 2 * HOUR),
    )
    assert day["administrative_hours_lost"] == 2
    assert day["events"][2]["server"] == 2
    at_end = simulate_day(
        [
            Arrival(0, OPEN, None, 3 * HOUR),
            Arrival(1, OPEN, None, 3 * HOUR),
            Arrival(2, OPEN + 2 * HOUR - 30, None, 60),
        ],
        (OPEN, OPEN + 2 * HOUR),
    )
    assert at_end["events"][2]["server"] != 2


def test_lab_paired_comparison():
    # spec004:R5
    result = compare(LabConfig(seed=10, days=3, replications=3))
    for item in result["metrics"].values():
        for sample in item.values():
            assert 0 <= sample["count"] <= 3
            if sample["mean"] is not None:
                assert sample["p05"] <= sample["p95"]
    assert result["metrics"]["completed"]["difference"]["mean"] == 0
    no_walkins = compare(LabConfig(days=2, replications=2, walkins_mean=0))
    assert no_walkins["metrics"]["walkins_p90"]["baseline"] == {
        "count": 0,
        "mean": None,
        "p05": None,
        "p95": None,
    }


def test_lab_api_contract():
    # spec004:R6
    client = TestClient(app)
    response = client.post(
        "/api/v1/laboratory/comparisons", json={"seed": 7, "days": 2, "replications": 2}
    )
    assert response.status_code == 200
    assert response.json() == compare(LabConfig(seed=7, days=2, replications=2))
    assert (
        client.post("/api/v1/laboratory/comparisons", json={"replications": 31}).status_code == 422
    )
    assert (
        client.post("/api/v1/laboratory/comparisons", json={"seed": 1, "sql": "SELECT"}).status_code
        == 422
    )
    assert (
        client.post("/api/v1/laboratory/comparisons", json={"start_date": "0001-01-01"}).status_code
        == 422
    )
