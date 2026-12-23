"""Regression tests for dashboard API request and error handling."""

import pytest


def test_localized_specialties_use_stable_api_identifiers():
    # spec002:R3, R4 — Browser state may contain labels from either language.
    from clinicops.dashboard_api import canonical_specialties

    assert canonical_specialties(
        ["Cardiología", "Dermatology", "Medicina general", "Pediatría"]
    ) == ("Cardiology", "Dermatology", "General medicine", "Pediatrics")
    assert canonical_specialties(["Cardiology"]) == ("Cardiology",)
    with pytest.raises(ValueError):
        canonical_specialties(["unknown"])


def test_validation_error_is_not_presented_as_connection_error():
    # spec002:R3 — An HTTP 422 must not be labeled as an unavailable API.
    from clinicops.dashboard_api import APIUnavailable, user_error_key

    assert user_error_key(APIUnavailable("invalid_specialty")) == "invalid_specialty"
    assert user_error_key(APIUnavailable("invalid_date_range")) == "invalid_date_range"
    assert user_error_key(APIUnavailable("database_unavailable")) == "api_error"
    assert user_error_key(APIUnavailable("dataset_limit_reached")) == "dataset_limit"


def test_localized_labels_are_normalized_before_api_request(api_server):
    # spec002:R3, R4 — Reproduce the observed 422 and verify the corrected request.
    import httpx

    from clinicops.dashboard_api import specialty_query

    dataset = httpx.post(api_server + "/datasets", json={"seed": 42}, timeout=60).json()
    dataset_id = dataset["dataset"]["dataset_id"]
    endpoint = api_server + f"/datasets/{dataset_id}/metrics"
    before = httpx.get(endpoint, params=[("specialty", "Cardiología")], timeout=60)
    assert before.status_code == 422
    assert before.json()["error"]["code"] == "invalid_specialty"
    after = httpx.get(endpoint, params=specialty_query(["Cardiología"]), timeout=60)
    assert after.status_code == 200
    assert {row["specialty"] for row in after.json()["rows"]} == {"Cardiology"}
