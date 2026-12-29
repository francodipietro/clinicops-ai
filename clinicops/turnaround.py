"""Bounded synthetic laboratory processing and result-availability scenarios."""

from __future__ import annotations

import heapq
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
from itertools import chain
from zoneinfo import ZoneInfo

import numpy as np

from clinicops.laboratory import VERSION as COLLECTION_VERSION
from clinicops.laboratory import (
    LabConfig,
    baseline_collection_events,
)

VERSION = "1.0.0"
LOCAL = ZoneInfo("America/Argentina/Buenos_Aires")
HOUR = 3600


@dataclass(frozen=True)
class TurnaroundConfig:
    seed: int = 42
    start_date: date = date(2025, 4, 1)
    days: int = 30
    replications: int = 30
    courier_available: bool = True
    local_probability: float = 0.70
    local_min_minutes: int = 10
    local_mode_minutes: int = 20
    local_max_minutes: int = 35
    referred_min_hours: int = 16
    referred_mode_hours: int = 20
    referred_max_hours: int = 24
    return_hours: int = 2
    followup_days: int = 14
    local_positions: int = 2


@dataclass(frozen=True)
class Analysis:
    day: date
    sequence: int
    ready: int
    route: str
    duration: int


def _midnight(day: date) -> int:
    return int(datetime.combine(day, time.min, LOCAL).timestamp())


def cohort(
    cfg: TurnaroundConfig, replication: int, stream: np.random.SeedSequence
) -> list[Analysis]:
    """Adapt one spec004 replication to stable, paired synthetic analysis inputs."""
    collection = LabConfig(
        seed=cfg.seed, start_date=cfg.start_date, days=cfg.days, replications=cfg.replications
    )
    history = LabConfig(
        seed=cfg.seed,
        start_date=cfg.start_date - timedelta(days=28),
        days=28,
        replications=cfg.replications,
    )
    history_stream = np.random.SeedSequence(cfg.seed).spawn(cfg.replications + 1)[0]
    lower = _midnight(cfg.start_date)
    upper = _midnight(cfg.start_date + timedelta(days=cfg.days))
    items = []
    events = chain(
        baseline_collection_events(history, np.random.default_rng(history_stream)),
        baseline_collection_events(collection, np.random.default_rng(stream)),
    )
    for day, event in events:
        ready = _midnight(day) + event["finish"]
        if not lower <= ready < upper:
            continue
        seq = event["sequence"]
        rng = np.random.default_rng(
            np.random.SeedSequence([cfg.seed, replication, day.toordinal(), seq, 5005])
        )
        if rng.random() < cfg.local_probability:
            route = "onsite"
            duration = int(
                rng.triangular(cfg.local_min_minutes, cfg.local_mode_minutes, cfg.local_max_minutes)
                * 60
            )
        else:
            route = "referred"
            duration = int(
                rng.triangular(
                    cfg.referred_min_hours, cfg.referred_mode_hours, cfg.referred_max_hours
                )
                * HOUR
            )
        items.append(Analysis(day, seq, ready, route, duration))
    return sorted(items, key=lambda item: (item.ready, item.day, item.sequence))


def _clock(day: date, hour: int) -> int:
    return int(datetime.combine(day, time(hour), LOCAL).timestamp())


def next_local_start(earliest: int) -> int:
    local = datetime.fromtimestamp(earliest, LOCAL)
    day = local.date()
    while True:
        if day.weekday() < 5:
            begin, end = _clock(day, 8), _clock(day, 18)
            if earliest < end:
                return max(earliest, begin)
        day += timedelta(days=1)
        earliest = _clock(day, 8)


def next_dispatch(ready: int, extra: bool) -> int:
    day = datetime.fromtimestamp(ready, LOCAL).date()
    while True:
        if day.weekday() < 5:
            for hour in (11, 15) if extra else (15,):
                departure = _clock(day, hour)
                if departure >= ready:
                    return departure
        day += timedelta(days=1)


def process(analyses: list[Analysis], cfg: TurnaroundConfig, *, extra: bool) -> list[dict]:
    """Compute ordered milestones; the caller controls censoring and aggregation."""
    servers = [0] * cfg.local_positions
    heapq.heapify(servers)
    records = []
    for item in sorted(analyses, key=lambda a: (a.ready, a.day, a.sequence)):
        if item.route == "onsite":
            available = heapq.heappop(servers)
            begin = next_local_start(max(item.ready, available))
            finish = begin + item.duration
            heapq.heappush(servers, finish)
            records.append(
                {
                    "key": (item.day, item.sequence),
                    "route": item.route,
                    "ready": item.ready,
                    "start": begin,
                    "processed": finish,
                    "available": finish,
                    "stages": {
                        "queue": (begin - item.ready) / HOUR,
                        "processing": item.duration / HOUR,
                    },
                }
            )
        else:
            departure = next_dispatch(item.ready, extra)
            finish = departure + item.duration
            available = finish + cfg.return_hours * HOUR
            records.append(
                {
                    "key": (item.day, item.sequence),
                    "route": item.route,
                    "ready": item.ready,
                    "dispatch": departure,
                    "processed": finish,
                    "available": available,
                    "stages": {
                        "dispatch_wait": (departure - item.ready) / HOUR,
                        "processing": item.duration / HOUR,
                        "return": cfg.return_hours,
                    },
                }
            )
    return records


def _quantile(values: list[float], q: float) -> float | None:
    return float(np.quantile(values, q, method="linear")) if values else None


def _summary(values: list[float]) -> dict:
    return {
        "count": len(values),
        "mean": float(np.mean(values)) if values else None,
        "p05": _quantile(values, 0.05),
        "p95": _quantile(values, 0.95),
    }


def metrics(records: list[dict], cutoff: int) -> dict[str, float | None]:
    result: dict[str, float | None] = {}
    for route in ("onsite", "referred"):
        group = [r for r in records if r["route"] == route]
        complete = [r for r in group if r["available"] < cutoff]
        times = [(r["available"] - r["ready"]) / HOUR for r in complete]
        result[f"{route}_cohort"] = float(len(group))
        result[f"{route}_completed"] = float(len(complete))
        result[f"{route}_censored"] = float(len(group) - len(complete))
        result[f"{route}_median"] = _quantile(times, 0.5)
        result[f"{route}_p90"] = _quantile(times, 0.9)
        for stage in (
            ("queue", "processing")
            if route == "onsite"
            else ("dispatch_wait", "processing", "return")
        ):
            values = [r["stages"][stage] for r in complete]
            result[f"{route}_{stage}"] = float(np.mean(values)) if values else None
    referred = [r for r in records if r["route"] == "referred" and r["dispatch"] < cutoff]
    result["dispatched"] = float(len(referred))
    result["departures"] = float(len({r["dispatch"] for r in referred}))
    return result


def compare_turnaround(cfg: TurnaroundConfig) -> dict:
    streams = np.random.SeedSequence(cfg.seed).spawn(cfg.replications + 1)
    cutoff_day = cfg.start_date + timedelta(days=cfg.days + cfg.followup_days)
    cutoff = _midnight(cutoff_day)
    baseline, alternative = [], []
    for index, stream in enumerate(streams[1:]):
        inputs = cohort(cfg, index, stream)
        baseline.append(metrics(process(inputs, cfg, extra=False), cutoff))
        if cfg.courier_available:
            alternative.append(metrics(process(inputs, cfg, extra=True), cutoff))
    output = {}
    for key in baseline[0]:
        b = [value for row in baseline if (value := row[key]) is not None]
        a = [value for row in alternative if (value := row[key]) is not None]
        delta = [
            right - left
            for x, y in zip(baseline, alternative)
            if (left := x[key]) is not None and (right := y[key]) is not None
        ]
        output[key] = {
            "baseline": _summary(b),
            "alternative": _summary(a),
            "difference": _summary(delta),
        }
    return {
        "origin": "synthetic",
        "version": VERSION,
        "collection_version": COLLECTION_VERSION,
        "config": {**asdict(cfg), "start_date": cfg.start_date.isoformat()},
        "cohort_end_exclusive": (cfg.start_date + timedelta(days=cfg.days)).isoformat(),
        "followup_end_exclusive": cutoff_day.isoformat(),
        "feasible": cfg.courier_available,
        "metrics": output,
    }
