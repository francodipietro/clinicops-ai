"""Seeded, synthetic appointment histories; not representative of a real center."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
from itertools import pairwise
from random import Random
from zoneinfo import ZoneInfo

GENERATOR_VERSION = "0.2.0"
SPECIALTIES = ("General medicine", "Cardiology", "Dermatology", "Pediatrics")
TIMEZONE = ZoneInfo("America/Argentina/Buenos_Aires")


@dataclass(frozen=True)
class GenerationConfig:
    start_date: date = date(2024, 1, 1)
    end_date: date = date(2025, 6, 30)
    seed: int = 42
    booking_probability: float = 0.72
    no_show_probability: float = 0.12
    cancellation_probability: float = 0.08
    absence_probability: float = 0.03
    reschedule_probability: float = 0.03

    def __post_init__(self) -> None:
        if self.end_date < self.start_date:
            raise ValueError("end_date must not precede start_date")
        probabilities = (
            self.booking_probability,
            self.no_show_probability,
            self.cancellation_probability,
            self.absence_probability,
            self.reschedule_probability,
        )
        if any(not 0 <= p <= 1 for p in probabilities):
            raise ValueError("probabilities must be between zero and one")
        if (
            self.no_show_probability + self.cancellation_probability + self.reschedule_probability
            > 1
        ):
            raise ValueError("outcome probabilities must sum to at most one")


def generate(config: GenerationConfig) -> dict:
    """Return logically reproducible records with event timestamps in local time."""
    rng = Random(config.seed)
    sessions: list[dict] = []
    appointments: list[dict] = []
    day = config.start_date
    while day <= config.end_date:
        if day.weekday() < 5:
            for specialty_index, specialty in enumerate(SPECIALTIES):
                for half in range(2):
                    start = datetime.combine(day, time(8 + 5 * half), TIMEZONE)
                    session_id = f"{day.isoformat()}-{specialty_index}-{half}"
                    absent = rng.random() < config.absence_probability
                    sessions.append(
                        {
                            "id": session_id,
                            "specialty": specialty,
                            "professional_id": f"professional-{specialty_index * 2 + half + 1}",
                            "room_id": f"room-{specialty_index + 1}",
                            "start": start.isoformat(),
                            "end": (start + timedelta(hours=5)).isoformat(),
                            "unavailable": absent,
                        }
                    )
                    if absent:
                        continue
                    occupied = {
                        slot for slot in range(10) if rng.random() < config.booking_probability
                    }
                    for slot in sorted(occupied):
                        appointment_start = start + timedelta(minutes=slot * 30)
                        created = appointment_start - timedelta(days=rng.randint(2, 35))
                        outcome_draw = rng.random()
                        if outcome_draw < config.cancellation_probability:
                            status = "canceled"
                            changed_at = appointment_start - timedelta(hours=rng.randint(1, 36))
                        elif (
                            outcome_draw
                            < config.cancellation_probability + config.no_show_probability
                        ):
                            status = "no_show"
                            changed_at = appointment_start
                        else:
                            status = "attended"
                            changed_at = appointment_start
                        appointments.append(
                            {
                                "id": f"{session_id}-{slot}",
                                "session_id": session_id,
                                "start": appointment_start.isoformat(),
                                "end": (appointment_start + timedelta(minutes=30)).isoformat(),
                                "created_at": created.isoformat(),
                                "outcome": status,
                                "outcome_at": changed_at.isoformat(),
                            }
                        )
        day += timedelta(days=1)
    # Move a subset of attended bookings to a later, genuinely unbooked slot.
    # The original remains as a separate outcome and the replacement references it.
    used = {(a["session_id"], a["start"]) for a in appointments}
    replacements = []
    sessions_by_id = {session["id"]: session for session in sessions}
    for appointment in appointments:
        start = datetime.fromisoformat(appointment["start"])
        if appointment["outcome"] != "attended" or rng.random() >= config.reschedule_probability:
            continue
        candidate = start + timedelta(minutes=30)
        session_end = datetime.fromisoformat(sessions_by_id[appointment["session_id"]]["end"])
        if (
            candidate + timedelta(minutes=30) > session_end
            or (appointment["session_id"], candidate.isoformat()) in used
        ):
            continue
        change = start - timedelta(hours=1)
        appointment["outcome"] = "rescheduled"
        appointment["outcome_at"] = change.isoformat()
        replacement = dict(appointment)
        replacement.update(
            id=appointment["id"] + "-rescheduled",
            start=candidate.isoformat(),
            end=(candidate + timedelta(minutes=30)).isoformat(),
            created_at=change.isoformat(),
            outcome="attended",
            outcome_at=candidate.isoformat(),
            rescheduled_from=appointment["id"],
        )
        replacements.append(replacement)
        used.add((appointment["session_id"], candidate.isoformat()))
    appointments.extend(replacements)
    configuration = asdict(config)
    configuration["start_date"] = config.start_date.isoformat()
    configuration["end_date"] = config.end_date.isoformat()
    return {
        "metadata": {
            "origin": "synthetic",
            "generator_version": GENERATOR_VERSION,
            "config": configuration,
        },
        "sessions": sessions,
        "appointments": appointments,
    }


def validate(dataset: dict) -> None:
    """Reject invalid relations, timestamps and overlapping resource allocations."""
    if dataset.get("metadata", {}).get("origin") != "synthetic":
        raise ValueError("synthetic provenance is required")
    sessions = dataset["sessions"]
    appointments = dataset["appointments"]
    by_id = {}
    for session in sessions:
        if session["id"] in by_id:
            raise ValueError("duplicate session id")
        start, end = (datetime.fromisoformat(session[k]) for k in ("start", "end"))
        if start.tzinfo is None or end.tzinfo is None or start >= end:
            raise ValueError("invalid session time")
        by_id[session["id"]] = session
    for resource in ("professional_id", "room_id"):
        ordered = sorted(sessions, key=lambda s: (s[resource], datetime.fromisoformat(s["start"])))
        for previous, current in pairwise(ordered):
            if previous[resource] == current[resource] and datetime.fromisoformat(
                previous["end"]
            ) > datetime.fromisoformat(current["start"]):
                raise ValueError(f"overlapping {resource} sessions")
    seen = set()
    slots: dict[str, list[tuple[datetime, datetime]]] = {}
    for appointment in appointments:
        if appointment["id"] in seen:
            raise ValueError("duplicate appointment id")
        seen.add(appointment["id"])
        session = by_id.get(appointment["session_id"])
        if session is None:
            raise ValueError("unknown session")
        if session["unavailable"]:
            raise ValueError("appointment in unavailable session")
        created, start, end = (
            datetime.fromisoformat(appointment[k]) for k in ("created_at", "start", "end")
        )
        outcome = appointment["outcome"]
        outcome_at = (
            datetime.fromisoformat(appointment["outcome_at"])
            if appointment["outcome_at"] is not None
            else None
        )
        if any(t.tzinfo is None for t in (created, start, end)) or (
            outcome_at is not None and outcome_at.tzinfo is None
        ):
            raise ValueError("timezone required")
        if not (
            created < start < end
            and datetime.fromisoformat(session["start"]) <= start
            and end <= datetime.fromisoformat(session["end"])
        ):
            raise ValueError("invalid appointment chronology")
        if outcome not in {"attended", "no_show", "canceled", "rescheduled", "unresolved"}:
            raise ValueError("unsupported outcome")
        if outcome == "unresolved":
            if outcome_at is not None:
                raise ValueError("unresolved outcome cannot have an outcome timestamp")
        elif (
            outcome_at is None
            or outcome_at < created
            or (outcome in {"canceled", "rescheduled"} and outcome_at >= start)
            or (outcome in {"attended", "no_show"} and outcome_at < start)
        ):
            raise ValueError("invalid outcome chronology")
        slots.setdefault(session["id"], []).append((start, end))
    by_appointment = {a["id"]: a for a in appointments}
    for appointment in appointments:
        if "rescheduled_from" in appointment:
            original = by_appointment.get(appointment["rescheduled_from"])
            if (
                not original
                or original["outcome"] != "rescheduled"
                or original["outcome_at"] != appointment["created_at"]
            ):
                raise ValueError("invalid reschedule reference")
    for intervals in slots.values():
        ordered = sorted(intervals)
        if any(a[1] > b[0] for a, b in pairwise(ordered)):
            raise ValueError("overlapping appointments")
