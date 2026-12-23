import ast
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import httpx
import numpy as np
import pandas as pd
import pytest

from clinicops.analytics import daily_metrics
from clinicops.forecast import evaluate, forecast_for_date
from clinicops.synthetic import GenerationConfig, generate


def _dataset(url):
    response = httpx.post(url + "/datasets", json={"seed": 42}, timeout=60)
    assert response.status_code in (200, 201)
    return response.json()["dataset"]["dataset_id"]


def test_api_contract_and_provenance(api_server):
    # spec002:R1
    dataset_id = _dataset(api_server)
    response = httpx.get(api_server + "/datasets/" + dataset_id, timeout=30)
    assert response.status_code == 200
    assert response.json()["dataset"]["origin"] == "synthetic"
    assert response.json()["dataset"]["config"]["seed"] == 42
    schema = httpx.get(api_server.removesuffix("/api/v1") + "/openapi.json", timeout=30).json()
    assert "/api/v1/datasets/{dataset_id}/metrics" in schema["paths"]
    assert "/api/v1/datasets/{dataset_id}/forecasts" in schema["paths"]
    assert "MetricRow" in schema["components"]["schemas"]
    assert "ForecastRow" in schema["components"]["schemas"]
    assert "201" in schema["paths"]["/api/v1/datasets"]["post"]["responses"]


def test_api_domain_equivalence_seed42(api_server):
    # spec002:R2
    dataset_id = _dataset(api_server)
    dataset = generate(GenerationConfig(seed=42))
    expected = daily_metrics(dataset)
    payload = httpx.get(api_server + f"/datasets/{dataset_id}/metrics", timeout=60).json()
    actual = pd.DataFrame(payload["rows"])
    expected["date"] = expected["date"].astype(str)
    pd.testing.assert_frame_equal(
        actual[expected.columns], expected, check_dtype=False, check_exact=False, atol=1e-10, rtol=0
    )
    expected_forecast = forecast_for_date(expected, date(2025, 4, 1))
    forecast = httpx.get(
        api_server + f"/datasets/{dataset_id}/forecasts", params={"date": "2025-04-01"}, timeout=60
    ).json()
    observed_forecast = pd.DataFrame(forecast["rows"])
    np.testing.assert_allclose(
        observed_forecast["prediction"], expected_forecast["prediction"], rtol=0, atol=1e-10
    )
    np.testing.assert_allclose(
        observed_forecast["lower"], expected_forecast["lower"], rtol=0, atol=1e-10
    )
    np.testing.assert_allclose(
        observed_forecast["upper"], expected_forecast["upper"], rtol=0, atol=1e-10
    )
    result = evaluate(expected)
    actual_evaluation = httpx.get(
        api_server + f"/datasets/{dataset_id}/evaluation", timeout=60
    ).json()
    assert actual_evaluation["selected_model"] == result.selected_model
    pd.testing.assert_frame_equal(
        pd.DataFrame(actual_evaluation["rows"])[result.summary.columns],
        result.summary,
        check_dtype=False,
        check_exact=False,
        atol=1e-10,
        rtol=0,
    )
    assert len(dataset["sessions"]) == 3128
    assert len(dataset["appointments"]) == 21888
    assert len(payload["rows"]) == 1564
    assert sum(r["booked"] for r in payload["rows"]) == 21207
    assert sum(r["no_show"] for r in payload["rows"]) == 2710
    assert sum(r["capacity_minutes"] for r in payload["rows"]) == 909900
    assert sum(r["booked_minutes"] for r in payload["rows"]) == 636210
    assert result.selected_model == "baseline"
    # Compare every held-out specialty-day forecast through the actual HTTP API.
    expected_predictions = result.predictions.copy()
    expected_predictions["date"] = pd.to_datetime(expected_predictions["date"])
    with httpx.Client(timeout=60) as client:
        for target in sorted(expected_predictions["date"].unique()):
            day = pd.Timestamp(target).strftime("%Y-%m-%d")
            response = client.get(
                api_server + f"/datasets/{dataset_id}/forecasts", params={"date": day}
            )
            assert response.status_code == 200
            observed = (
                pd.DataFrame(response.json()["rows"])
                .sort_values("specialty")
                .reset_index(drop=True)
            )
            reference = (
                expected_predictions[expected_predictions["date"] == target]
                .sort_values("specialty")
                .reset_index(drop=True)
            )
            assert observed["specialty"].tolist() == reference["specialty"].tolist()
            assert observed["booked"].tolist() == reference["booked"].tolist()
            for field in ("prediction", "lower", "upper"):
                np.testing.assert_allclose(
                    observed[field], reference[field], rtol=0, atol=1e-10, equal_nan=True
                )
    filtered = httpx.get(
        api_server + f"/datasets/{dataset_id}/metrics",
        params={"start_date": "2025-04-01", "end_date": "2025-04-01", "specialty": "Cardiology"},
        timeout=30,
    ).json()
    assert len(filtered["rows"]) == 1
    assert filtered["rows"][0]["specialty"] == "Cardiology"
    empty = httpx.get(
        api_server + f"/datasets/{dataset_id}/metrics",
        params={"start_date": "2025-04-05", "end_date": "2025-04-05"},
        timeout=30,
    ).json()
    assert empty["rows"] == [] and empty["totals"]["no_show_rate"] is None


def test_api_invalid_and_bounded_inputs(api_server):
    # spec002:R5
    dataset_id = _dataset(api_server)
    assert httpx.post(api_server + "/datasets", json={"seed": -1}).status_code == 422
    assert (
        httpx.post(api_server + "/datasets", json={"seed": 1, "sql": "SELECT 1"}).status_code == 422
    )
    endpoint = api_server + f"/datasets/{dataset_id}/metrics"
    for params in (
        {"start_date": "nonsense"},
        {"start_date": "2026-01-01"},
        {"specialty": "unknown"},
        {"sql": "SELECT 1"},
    ):
        response = httpx.get(endpoint, params=params, timeout=30)
        assert response.status_code == 422
        assert "error" in response.json()
    assert httpx.post(api_server + "/datasets", content=b"x" * 4097).status_code == 413
    preflight = httpx.options(
        api_server + "/datasets",
        headers={"Origin": "http://untrusted.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in preflight.headers
    assert httpx.get(api_server + "/not-a-route").status_code == 404
    assert (
        httpx.get(api_server + "/datasets/00000000-0000-0000-0000-000000000000").status_code == 404
    )


def test_dashboard_uses_api_only():
    # spec002:R3
    source = Path("app.py").read_text()
    imports = [
        node.module for node in ast.walk(ast.parse(source)) if isinstance(node, ast.ImportFrom)
    ]
    assert "clinicops.dashboard_api" in imports
    assert not set(imports) & {
        "clinicops.synthetic",
        "clinicops.analytics",
        "clinicops.forecast",
        "clinicops.store",
    }


def test_postgres_persistence_and_provenance(postgres_test):
    # spec002:R7
    from clinicops.store import create_or_reuse, read_dataset

    dataset_id, _ = create_or_reuse(42)
    data = read_dataset(dataset_id)
    assert data["metadata"]["config"]["seed"] == 42
    assert len(data["sessions"]) == 3128 and len(data["appointments"]) == 21888
    import psycopg

    with psycopg.connect(postgres_test["url"]) as connection:
        count = connection.execute(
            "SELECT count(*) FROM appointments WHERE rescheduled_from IS NOT NULL AND dataset_id = %s",
            (dataset_id,),
        ).fetchone()[0]
    assert count == sum("rescheduled_from" in row for row in data["appointments"]) > 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(create_or_reuse, [12345, 12345]))
    assert results[0][0] == results[1][0]
    assert sorted(result[1] for result in results) == [False, True]


def test_postgres_atomic_load_and_integrity(postgres_test, monkeypatch):
    # spec002:R8
    import psycopg

    from clinicops import store
    from clinicops.synthetic import GenerationConfig, generate

    broken = generate(GenerationConfig(start_date=date(2025, 1, 6), end_date=date(2025, 1, 6)))
    broken["appointments"][0]["session_id"] = "does-not-exist"
    monkeypatch.setattr(store, "generate", lambda _: broken)
    monkeypatch.setattr(store, "validate", lambda _: None)
    dataset_id, _, _ = store.dataset_identity(987654)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        store.create_or_reuse(987654)
    assert store.read_dataset(dataset_id) is None
    valid = generate(GenerationConfig(start_date=date(2025, 1, 6), end_date=date(2025, 1, 6)))
    valid["appointments"][0]["created_at"] = valid["appointments"][0]["end"]
    monkeypatch.setattr(store, "generate", lambda _: valid)
    second_id, _, _ = store.dataset_identity(987655)
    with pytest.raises(psycopg.errors.CheckViolation):
        store.create_or_reuse(987655)
    assert store.read_dataset(second_id) is None


def test_dashboard_api_unavailable(monkeypatch):
    # spec002:R3
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("CLINICOPS_API_URL", "http://127.0.0.1:1/api/v1")
    app = AppTest.from_file(Path("app.py").resolve(), default_timeout=20).run()
    assert not app.exception
    assert app.error and "API" in app.error[0].value
    app.radio[0].set_value("en").run()
    assert app.error and "unavailable" in app.error[0].value


def test_postgres_migrations_and_recovery(postgres_test):
    # spec002:R9
    import subprocess
    import sys
    import uuid

    import psycopg

    from clinicops.store import create_or_reuse

    create_or_reuse(42)
    container = postgres_test["container"]
    # A second upgrade is non-destructive; restore into a newly created, isolated database.
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
    dump = subprocess.check_output(
        [
            "docker",
            "exec",
            container,
            "pg_dump",
            "-U",
            "clinicops_test",
            "--no-owner",
            "--no-privileges",
            "clinicops_test",
        ]
    )
    restored_name = "restore_" + uuid.uuid4().hex[:12]
    subprocess.run(
        ["docker", "exec", container, "createdb", "-U", "clinicops_test", restored_name], check=True
    )
    subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            container,
            "psql",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "clinicops_test",
            "-d",
            restored_name,
        ],
        input=dump,
        stdout=subprocess.DEVNULL,
        check=True,
    )
    restored_url = postgres_test["url"].rsplit("/", 1)[0] + "/" + restored_name
    with (
        psycopg.connect(postgres_test["url"]) as original,
        psycopg.connect(restored_url) as restored,
    ):
        assert (
            original.execute("SELECT count(*) FROM appointments").fetchone()
            == restored.execute("SELECT count(*) FROM appointments").fetchone()
        )
        assert restored.execute("SELECT version_num FROM alembic_version").fetchone() == ("0003",)


def test_dataset_quota_keeps_existing_datasets(postgres_test, monkeypatch):
    # spec002:R5, R7
    from clinicops.store import DatasetLimitReached, create_or_reuse, read_dataset

    dataset_id, _ = create_or_reuse(42)
    monkeypatch.setenv("CLINICOPS_MAX_DATASETS", "1")
    assert create_or_reuse(42) == (dataset_id, False)
    with pytest.raises(DatasetLimitReached):
        create_or_reuse(7654321)
    assert read_dataset(dataset_id) is not None


def test_database_unavailable_returns_safe_error(monkeypatch):
    # spec002:R3, R5
    import asyncio

    from clinicops.api import app

    monkeypatch.setenv(
        "CLINICOPS_DATABASE_URL",
        "postgresql://unused:secret@127.0.0.1:1/unavailable?connect_timeout=1",
    )

    async def call():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get("/api/v1/health")

    response = asyncio.run(call())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
    assert "secret" not in response.text


def test_api_restart_preserves_dataset(postgres_test):
    # spec002:R6, R7
    import os
    import socket
    import subprocess
    import sys
    import time

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}/api/v1"
    env = os.environ.copy()
    env["CLINICOPS_DATABASE_URL"] = postgres_test["url"]

    def start():
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "clinicops.api:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 30
        while True:
            try:
                if httpx.get(base + "/health", timeout=1).status_code == 200:
                    return process
            except httpx.HTTPError:
                pass
            if process.poll() is not None or time.monotonic() >= deadline:
                process.terminate()
                process.wait(timeout=10)
                raise AssertionError("API did not start")
            time.sleep(0.1)

    first = start()
    try:
        response = httpx.post(base + "/datasets", json={"seed": 42}, timeout=60)
        assert response.status_code in (200, 201)
        dataset_id = response.json()["dataset"]["dataset_id"]
    finally:
        first.terminate()
        first.wait(timeout=10)
    second = start()
    try:
        restored = httpx.get(base + f"/datasets/{dataset_id}", timeout=30)
        assert restored.status_code == 200
        assert restored.json()["dataset"]["config"]["seed"] == 42
    finally:
        second.terminate()
        second.wait(timeout=10)


def test_api_dashboard_local_workflow(api_server):
    # spec002:R4, R6
    from streamlit.testing.v1 import AppTest

    response = httpx.get(api_server + "/health", timeout=10)
    assert response.json()["status"] == "ok"
    app = AppTest.from_file(Path("app.py").resolve(), default_timeout=60).run()
    assert not app.exception and not app.error
    assert app.tabs[0].label == "Actividad histórica"
    assert app.dataframe[0].value["Turnos reservados"].sum() == 21207


def test_dashboard_equivalent_user_flows(api_server):
    # spec002:R4
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(Path("app.py").resolve(), default_timeout=60).run()
    assert not app.exception and not app.error
    assert app.radio[0].value == "es"
    assert len(app.tabs) == 4
    assert int(app.dataframe[0].value["Turnos reservados"].sum()) == 21207
    app.sidebar.multiselect[0].set_value(["Cardiology"]).run()
    assert list(app.dataframe[0].value["Especialidad"]) == ["Cardiología"]
    app.radio[0].set_value("en").run()
    assert list(app.dataframe[0].value["Specialty"]) == ["Cardiology"]
    assert "Expected no-shows" in app.dataframe[1].value.columns
    assert not app.exception and not app.error


def test_concurrent_api_creates_one_dataset(api_server):
    # spec002:R7
    def create(_):
        response = httpx.post(api_server + "/datasets", json={"seed": 224466}, timeout=60)
        return response.status_code, response.json()["dataset"]["dataset_id"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(create, range(2)))
    assert sorted(status for status, _ in results) == [200, 201]
    assert results[0][1] == results[1][1]


def test_dataset_identity_covers_configuration_and_generator_version(monkeypatch):
    # spec002:R7
    from clinicops import store
    from clinicops.synthetic import GenerationConfig

    first = store.dataset_identity(42)[0]
    assert store.dataset_identity(43)[0] != first
    original_version = store.GENERATOR_VERSION
    monkeypatch.setattr(store, "GENERATOR_VERSION", "future-version")
    assert store.dataset_identity(42)[0] != first
    monkeypatch.setattr(store, "GENERATOR_VERSION", original_version)
    monkeypatch.setattr(
        store, "GenerationConfig", lambda seed: GenerationConfig(seed=seed, booking_probability=0.5)
    )
    assert store.dataset_identity(42)[0] != first


def test_api_dataset_quota_error_is_structured(postgres_test, monkeypatch):
    # spec002:R5, R7
    import asyncio

    from clinicops.api import app
    from clinicops.store import create_or_reuse

    create_or_reuse(42)
    monkeypatch.setenv("CLINICOPS_MAX_DATASETS", "1")

    async def call():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post("/api/v1/datasets", json={"seed": 989898})

    response = asyncio.run(call())
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "dataset_limit_reached"


def test_health_requires_current_schema(postgres_test):
    # spec002:R6, R9
    import asyncio

    import psycopg

    from clinicops.api import app

    with psycopg.connect(postgres_test["url"]) as connection:
        connection.execute("UPDATE alembic_version SET version_num = '0002'")

    async def call():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get("/api/v1/health")

    try:
        response = asyncio.run(call())
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "database_unavailable"
    finally:
        with psycopg.connect(postgres_test["url"]) as connection:
            connection.execute("UPDATE alembic_version SET version_num = '0003'")
