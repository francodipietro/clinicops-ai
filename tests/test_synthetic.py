from copy import deepcopy
from datetime import date

import pytest

from clinicops.synthetic import GenerationConfig, generate, validate


@pytest.fixture
def data():
    return generate(GenerationConfig(start_date=date(2025, 1, 6), end_date=date(2025, 1, 10)))


def test_seeded_generation_reproduces_records_and_metadata(data):
    # spec001:R1, R3
    config = GenerationConfig(start_date=date(2025, 1, 6), end_date=date(2025, 1, 10))
    assert generate(config) == data
    assert (
        generate(GenerationConfig(start_date=config.start_date, end_date=config.end_date, seed=43))
        != data
    )
    assert data["metadata"]["origin"] == "synthetic"
    assert data["metadata"]["config"]["seed"] == 42


def test_generated_records_are_valid(data):
    # spec001:R2
    assert len(data["sessions"]) == 40
    assert data["appointments"]
    validate(data)


@pytest.mark.parametrize(
    "fault", ["reference", "chronology", "room", "professional", "slot", "provenance"]
)
def test_dataset_integrity_and_invalid_records(data, fault):
    # spec001:R2, R11
    invalid = deepcopy(data)
    if fault == "reference":
        invalid["appointments"][0]["session_id"] = "missing"
    elif fault == "chronology":
        invalid["appointments"][0]["created_at"] = invalid["appointments"][0]["end"]
    elif fault in {"room", "professional"}:
        session = deepcopy(invalid["sessions"][0])
        session["id"] = "duplicate-resource"
        if fault == "room":
            session["professional_id"] = "other-professional"
        else:
            session["room_id"] = "other-room"
        invalid["sessions"].append(session)
    elif fault == "slot":
        duplicate = deepcopy(invalid["appointments"][0])
        duplicate["id"] = "other-appointment"
        invalid["appointments"].append(duplicate)
    else:
        invalid["metadata"]["origin"] = "external"
    with pytest.raises(ValueError):
        validate(invalid)


def test_reject_invalid_configuration():
    # spec001:R1
    with pytest.raises(ValueError):
        GenerationConfig(no_show_probability=0.8, cancellation_probability=0.4)
    with pytest.raises(ValueError):
        GenerationConfig(start_date=date(2025, 1, 2), end_date=date(2025, 1, 1))
