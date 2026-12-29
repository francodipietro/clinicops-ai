"""spec005: reproducibility, routes, time boundaries and API contract."""

from datetime import date, timedelta

import numpy as np
from fastapi.testclient import TestClient

from clinicops.api import app
from clinicops.laboratory import LabConfig, baseline_collection_events
from clinicops.turnaround import (
    HOUR,
    Analysis,
    TurnaroundConfig,
    _clock,
    cohort,
    compare_turnaround,
    metrics,
    next_dispatch,
    next_local_start,
    process,
)


def _inputs(cfg, replication=0):
    stream = np.random.SeedSequence(cfg.seed).spawn(cfg.replications + 1)[replication + 1]
    return cohort(cfg, replication, stream)


def test_turnaround_lineage(monkeypatch):
    # spec005:R1 — reproducible baseline collection lineage, stable within cohort.
    cfg = TurnaroundConfig(seed=42, start_date=date(2025, 4, 1), days=3, replications=2)
    first = _inputs(cfg)
    assert first == _inputs(cfg)
    assert first != _inputs(
        TurnaroundConfig(seed=43, start_date=cfg.start_date, days=3, replications=2)
    )
    assert len({(item.day, item.sequence) for item in first}) == len(first)
    assert all(
        _clock(cfg.start_date, 0) <= item.ready < _clock(date(2025, 4, 4), 0) for item in first
    )
    lab = LabConfig(seed=42, start_date=cfg.start_date, days=3, replications=2)
    stream = np.random.SeedSequence(42).spawn(3)[1]
    events = list(baseline_collection_events(lab, np.random.default_rng(stream)))
    assert {(item.day, item.sequence) for item in first} == {
        (day, event["sequence"]) for day, event in events
    }

    def synthetic_boundary(collection, rng):
        del rng
        if collection.start_date < cfg.start_date:
            yield cfg.start_date - timedelta(days=1), {"finish": 24 * HOUR + 10, "sequence": 0}

    monkeypatch.setattr("clinicops.turnaround.baseline_collection_events", synthetic_boundary)
    crossing = _inputs(cfg)
    assert len(crossing) == 1 and crossing[0].ready == _clock(cfg.start_date, 0) + 10


def test_turnaround_event_order():
    # spec005:R2 — both routes have ordered milestones and stage sums.
    day = date(2025, 4, 7)
    cfg = TurnaroundConfig()
    items = [
        Analysis(day, 1, _clock(day, 9), "onsite", HOUR),
        Analysis(day, 2, _clock(day, 10), "referred", 20 * HOUR),
    ]
    local, referred = process(items, cfg, extra=False)
    assert local["ready"] <= local["start"] <= local["processed"] == local["available"]
    assert (
        referred["ready"] <= referred["dispatch"] <= referred["processed"] <= referred["available"]
    )
    for record in (local, referred):
        assert sum(record["stages"].values()) == (record["available"] - record["ready"]) / HOUR


def test_turnaround_metrics():
    # spec005:R3 — incomplete cases are censored rather than treated as completed.
    day = date(2025, 4, 7)
    records = process(
        [
            Analysis(day, 0, _clock(day, 9), "onsite", HOUR),
            Analysis(day, 1, _clock(day, 10), "referred", 20 * HOUR),
        ],
        TurnaroundConfig(),
        extra=False,
    )
    output = metrics(records, _clock(day, 18))
    assert output["onsite_median"] == 1
    assert output["onsite_queue"] == 0
    assert output["onsite_processing"] == 1
    assert output["referred_cohort"] == 1 and output["referred_censored"] == 1
    assert output["referred_median"] is None
    assert metrics([], _clock(day, 18))["onsite_p90"] is None
    assert metrics(records, records[0]["available"])["onsite_censored"] == 1
    completed = metrics(records, _clock(date(2025, 4, 9), 0))
    assert completed["referred_median"] == 27
    assert completed["referred_dispatch_wait"] == 5
    three = process(
        [Analysis(day, i, _clock(day, 9), "onsite", (i + 1) * HOUR) for i in range(3)],
        TurnaroundConfig(),
        extra=False,
    )
    assert metrics(three, _clock(day, 18))["onsite_median"] == 2
    assert metrics(three, _clock(day, 18))["onsite_p90"] == 3.6


def test_turnaround_dispatch():
    # spec005:R4 — exact pickup and weekends, route comparison and feasibility.
    friday, monday = date(2025, 4, 11), date(2025, 4, 14)
    assert next_dispatch(_clock(friday, 15), False) == _clock(friday, 15)
    assert next_dispatch(_clock(friday, 15) + 1, False) == _clock(monday, 15)
    assert next_dispatch(_clock(friday, 11), True) == _clock(friday, 11)
    pair = [
        Analysis(friday, 0, _clock(friday, 10), "referred", 20 * HOUR),
        Analysis(friday, 1, _clock(friday, 12), "referred", 20 * HOUR),
    ]
    cutoff = _clock(date(2025, 4, 16), 0)
    assert metrics(process(pair, TurnaroundConfig(), extra=False), cutoff)["departures"] == 1
    assert metrics(process(pair, TurnaroundConfig(), extra=True), cutoff)["departures"] == 2
    cfg = TurnaroundConfig(seed=7, days=3, replications=2)
    result = compare_turnaround(cfg)
    inputs = _inputs(cfg)
    before = process(inputs, cfg, extra=False)
    after = process(inputs, cfg, extra=True)
    assert [(r["key"], r["route"], r["stages"]["processing"]) for r in before] == [
        (r["key"], r["route"], r["stages"]["processing"]) for r in after
    ]
    for key in result["metrics"]:
        if key.startswith("onsite_"):
            assert result["metrics"][key]["difference"]["mean"] == 0
    assert result["metrics"]["departures"]["difference"]["mean"] >= 0
    disabled = compare_turnaround(
        TurnaroundConfig(seed=7, days=3, replications=2, courier_available=False)
    )
    assert not disabled["feasible"]
    assert disabled["metrics"]["referred_median"]["alternative"]["mean"] is None
    assert disabled["metrics"]["referred_median"]["difference"]["count"] == 0


def test_turnaround_processing():
    # spec005:R5 — two positions, stable FIFO, non-preemption and closure.
    fri, mon = date(2025, 4, 11), date(2025, 4, 14)
    items = [Analysis(fri, seq, _clock(fri, 17), "onsite", 2 * HOUR) for seq in (2, 0, 1)]
    output = process(items, TurnaroundConfig(), extra=False)
    assert [r["key"][1] for r in output] == [0, 1, 2]
    assert [r["start"] for r in output] == [_clock(fri, 17), _clock(fri, 17), _clock(mon, 8)]
    assert output[0]["available"] == _clock(fri, 19)
    assert next_local_start(_clock(fri, 18)) == _clock(mon, 8)
    assert next_local_start(_clock(mon, 7)) == _clock(mon, 8)
    inputs = _inputs(TurnaroundConfig(days=3, replications=1))
    assert process(inputs, TurnaroundConfig(), extra=False) == process(
        inputs, TurnaroundConfig(), extra=False
    )


def test_turnaround_comparison():
    # spec005:R6 — paired summaries and empty groups.
    cfg = TurnaroundConfig(days=2, replications=2)
    assert compare_turnaround(cfg) == compare_turnaround(cfg)
    one = compare_turnaround(TurnaroundConfig(days=2, replications=1))
    for value in one["metrics"].values():
        baseline = value["baseline"]["mean"]
        alternative = value["alternative"]["mean"]
        if baseline is not None and alternative is not None:
            assert value["difference"]["mean"] == alternative - baseline
            assert value["difference"]["p05"] == value["difference"]["p95"]
    empty = compare_turnaround(
        TurnaroundConfig(start_date=date(2025, 4, 5), days=2, replications=2)
    )
    assert empty["metrics"]["onsite_cohort"]["baseline"]["mean"] == 0
    assert empty["metrics"]["onsite_median"]["baseline"]["mean"] is None
    assert empty["metrics"]["onsite_median"]["difference"]["count"] == 0


def test_turnaround_api_contract():
    # spec005:R7 — bounded request and aggregate-only response.
    client = TestClient(app)
    url = "/api/v1/laboratory/turnaround-comparisons"
    response = client.post(url, json={"seed": 7, "days": 2, "replications": 2})
    assert response.status_code == 200
    assert response.json() == compare_turnaround(TurnaroundConfig(seed=7, days=2, replications=2))
    assert "sequence" not in response.text and "ready" not in response.text
    for body in (
        {"replications": 31},
        {"days": 0},
        {"start_date": "0001-01-01"},
        {"seed": True},
        {"courier_available": "yes"},
        {"sql": "SELECT"},
    ):
        assert client.post(url, json=body).status_code == 422
    schema = client.get("/openapi.json").json()
    assert url in schema["paths"]
