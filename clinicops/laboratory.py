"""Reproducible synthetic laboratory collection queue and paired comparisons."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta
from typing import Literal

import numpy as np

VERSION = "1.0.0"
OPEN, CLOSE = 8 * 3600, 16 * 3600
HOUR = 3600


@dataclass(frozen=True)
class LabConfig:
    seed: int = 42
    start_date: date = date(2025, 4, 1)
    days: int = 30
    replications: int = 30
    qualified: bool = True
    available: bool = True
    appointments_mean: float = 55.0
    walkins_mean: float = 35.0
    no_show_probability: float = 0.10
    peak_fraction: float = 0.65
    peak_mean_seconds: int = 10 * HOUR
    peak_sd_seconds: int = 70 * 60
    registration_offset_sd_seconds: int = 12 * 60
    service_min_seconds: int = 4 * 60
    service_mode_seconds: int = 8 * 60
    service_max_seconds: int = 15 * 60


@dataclass(frozen=True)
class Arrival:
    sequence: int
    registration: int
    scheduled: int | None
    duration: int

    @property
    def group(self) -> Literal["appointments", "walkins"]:
        return "appointments" if self.scheduled is not None else "walkins"

    def priority(self, now: int) -> int:
        return int(
            not (
                self.scheduled is not None
                and self.registration <= self.scheduled + 900
                and now >= self.scheduled
            )
        )


def _day(rng: np.random.Generator, day: date, cfg: LabConfig) -> list[Arrival]:
    if day.weekday() >= 5:
        return []
    records: list[Arrival] = []

    def time_of_day() -> int:
        value = (
            rng.normal(cfg.peak_mean_seconds, cfg.peak_sd_seconds)
            if rng.random() < cfg.peak_fraction
            else rng.uniform(OPEN, CLOSE)
        )
        return int(np.clip(value, OPEN, CLOSE - 1))

    for scheduled_group, mean in ((True, cfg.appointments_mean), (False, cfg.walkins_mean)):
        for _ in range(rng.poisson(mean)):
            if scheduled_group and rng.random() < cfg.no_show_probability:
                continue
            proposed = time_of_day()
            scheduled = proposed if scheduled_group else None
            registration = (
                int(
                    np.clip(
                        proposed + rng.normal(0, cfg.registration_offset_sd_seconds),
                        OPEN,
                        CLOSE - 1,
                    )
                )
                if scheduled_group
                else proposed
            )
            duration = max(
                1,
                int(
                    rng.triangular(
                        cfg.service_min_seconds, cfg.service_mode_seconds, cfg.service_max_seconds
                    )
                ),
            )
            records.append(Arrival(len(records), registration, scheduled, duration))
    return records


def peak_window(history: list[list[Arrival]]) -> tuple[int, int]:
    """Choose two whole hours using past registrations only, breaking ties earliest."""
    scores = [
        (sum(start <= a.registration < start + 2 * HOUR for day in history for a in day), start)
        for start in range(OPEN, CLOSE - 2 * HOUR + 1, HOUR)
    ]
    start = max(scores, key=lambda x: (x[0], -x[1]))[1]
    return start, start + 2 * HOUR


def simulate_day(arrivals: list[Arrival], window: tuple[int, int] | None = None) -> dict:
    """Simulate one day; two regular servers remain for overtime, optional third is bounded."""
    incoming = sorted(
        (a for a in arrivals if OPEN <= a.registration < CLOSE),
        key=lambda a: (a.registration, a.sequence),
    )
    pending: list[Arrival] = []
    records: list[dict] = []
    busy_until = [OPEN, OPEN, OPEN]
    busy_seconds = 0
    index = 0
    now = OPEN
    while index < len(incoming) or pending:
        while index < len(incoming) and incoming[index].registration <= now:
            pending.append(incoming[index])
            index += 1
        pending.sort(key=lambda a: (a.priority(now), a.registration, a.sequence))
        for server in range(3):
            if not pending or busy_until[server] > now:
                continue
            if server == 2 and (window is None or not (window[0] <= now < window[1])):
                continue
            person = pending[0]
            if server == 2 and window is not None and now + person.duration > window[1]:
                continue
            pending.pop(0)
            finish = now + person.duration
            busy_until[server] = finish
            busy_seconds += person.duration
            records.append(
                {
                    "sequence": person.sequence,
                    "group": person.group,
                    "registration": person.registration,
                    "start": now,
                    "finish": finish,
                    "server": server,
                }
            )
        candidates = [busy_until[i] for i in range(2) if busy_until[i] > now]
        if index < len(incoming):
            candidates.append(incoming[index].registration)
        if window is not None:
            candidates.extend(t for t in (window[0], window[1], busy_until[2]) if t > now)
        for person in pending:
            if (
                person.scheduled is not None
                and person.registration <= person.scheduled + 900
                and person.scheduled > now
            ):
                candidates.append(person.scheduled)
        if not candidates:
            if pending:
                raise RuntimeError("Queue cannot progress")
            break
        now = min(candidates)
    overtime_seconds = 2 * max(0, max(busy_until[:2]) - CLOSE)
    denominator = 2 * (CLOSE - OPEN) + overtime_seconds + (2 * HOUR if window else 0)
    return {
        "events": records,
        "completed": len(records),
        "overtime_hours": overtime_seconds / HOUR,
        "utilization": busy_seconds / denominator,
        "administrative_hours_lost": 2.0 if window else 0.0,
        "busy_seconds": busy_seconds,
        "staffed_seconds": denominator,
    }


def baseline_collection_events(cfg: LabConfig, rng: np.random.Generator):
    """Yield usual-capacity synthetic collection events with their local calendar day.

    The caller supplies one spec004 replication stream. This adapter neither persists
    events nor changes the aggregate comparison API.
    """
    for offset in range(cfg.days):
        day = cfg.start_date + timedelta(days=offset)
        if day.weekday() < 5:
            for event in simulate_day(_day(rng, day, cfg))["events"]:
                yield day, event


def _quantile(values: list[float], q: float) -> float | None:
    return float(np.quantile(values, q, method="linear")) if values else None


def _metrics(days: list[dict]) -> dict[str, float | None]:
    result: dict[str, float | None] = {}
    for group in ("appointments", "walkins"):
        waits = [
            (e["start"] - e["registration"]) / 60
            for day in days
            for e in day["events"]
            if e["group"] == group
        ]
        result[f"{group}_count"] = float(len(waits))
        result[f"{group}_median"] = _quantile(waits, 0.5)
        result[f"{group}_p90"] = _quantile(waits, 0.9)
    result["completed"] = float(sum(d["completed"] for d in days))
    result["overtime_hours"] = sum(d["overtime_hours"] for d in days)
    result["administrative_hours_lost"] = sum(d["administrative_hours_lost"] for d in days)
    staffed = sum(d["staffed_seconds"] for d in days)
    result["utilization"] = sum(d["busy_seconds"] for d in days) / staffed if staffed else None
    return result


def _summary(values: list[float]) -> dict:
    return {
        "count": len(values),
        "mean": float(np.mean(values)) if values else None,
        "p05": _quantile(values, 0.05),
        "p95": _quantile(values, 0.95),
    }


def compare(cfg: LabConfig) -> dict:
    root = np.random.SeedSequence(cfg.seed)
    streams = root.spawn(cfg.replications + 1)
    history_rng = np.random.default_rng(streams[0])
    history = [_day(history_rng, cfg.start_date - timedelta(days=i), cfg) for i in range(28, 0, -1)]
    window = peak_window(history)
    feasible = cfg.qualified and cfg.available
    baseline: list[dict] = []
    alternative: list[dict] = []
    for stream in streams[1:]:
        rng = np.random.default_rng(stream)
        dates = [cfg.start_date + timedelta(days=i) for i in range(cfg.days)]
        inputs = [_day(rng, d, cfg) for d in dates if d.weekday() < 5]
        baseline.append(_metrics([simulate_day(arrivals) for arrivals in inputs]))
        if feasible:
            alternative.append(_metrics([simulate_day(arrivals, window) for arrivals in inputs]))
    metrics = {}
    for name in baseline[0]:
        base = [x[name] for x in baseline if x[name] is not None]
        alt = [x[name] for x in alternative if x[name] is not None]
        diff = [
            b[name] - a[name]
            for a, b in zip(baseline, alternative)
            if a[name] is not None and b[name] is not None
        ]
        metrics[name] = {
            "baseline": _summary(base),
            "alternative": _summary(alt),
            "difference": _summary(diff),
        }
    return {
        "origin": "synthetic",
        "version": VERSION,
        "config": {**asdict(cfg), "start_date": cfg.start_date.isoformat()},
        "history_start": (cfg.start_date - timedelta(days=28)).isoformat(),
        "history_end_exclusive": cfg.start_date.isoformat(),
        "window_start": f"{window[0] // HOUR:02d}:00",
        "window_end": f"{window[1] // HOUR:02d}:00",
        "feasible": feasible,
        "metrics": metrics,
    }
