"""Isolated PostgreSQL and API fixtures; never reuse the development volume."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psycopg
import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def postgres_test():
    command = [
        "docker",
        "run",
        "--rm",
        "-d",
        "-e",
        "POSTGRES_USER=clinicops_test",
        "-e",
        "POSTGRES_PASSWORD=isolated_test_only",
        "-e",
        "POSTGRES_DB=clinicops_test",
        "-p",
        "127.0.0.1::5432",
        "postgres:17-alpine",
    ]
    container = subprocess.check_output(command, text=True).strip()
    old_url = os.environ.get("CLINICOPS_DATABASE_URL")
    try:
        mapping = (
            subprocess.check_output(["docker", "port", container, "5432/tcp"], text=True)
            .strip()
            .splitlines()[0]
        )
        port = int(mapping.rsplit(":", 1)[1])
        url = f"postgresql://clinicops_test:isolated_test_only@127.0.0.1:{port}/clinicops_test"
        deadline = time.monotonic() + 60
        while True:
            try:
                with psycopg.connect(url, connect_timeout=1):
                    break
            except psycopg.OperationalError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.25)
        os.environ["CLINICOPS_DATABASE_URL"] = url
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, check=True)
        yield {"url": url, "container": container}
    finally:
        if old_url is None:
            os.environ.pop("CLINICOPS_DATABASE_URL", None)
        else:
            os.environ["CLINICOPS_DATABASE_URL"] = old_url
        subprocess.run(["docker", "rm", "-f", container], check=False, capture_output=True)


@pytest.fixture(scope="session")
def api_server(postgres_test):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}/api/v1"
    env = os.environ.copy()
    env["CLINICOPS_DATABASE_URL"] = postgres_test["url"]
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
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    old_url = os.environ.get("CLINICOPS_API_URL")
    try:
        deadline = time.monotonic() + 30
        while True:
            try:
                if httpx.get(url + "/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            if process.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError("Isolated API server failed to start")
            time.sleep(0.2)
        os.environ["CLINICOPS_API_URL"] = url
        yield url
    finally:
        if old_url is None:
            os.environ.pop("CLINICOPS_API_URL", None)
        else:
            os.environ["CLINICOPS_API_URL"] = old_url
        process.terminate()
        process.wait(timeout=10)
