import json
import subprocess
import sys

import duckdb


def test_reproducible_demo_workflow(tmp_path):
    # spec001:R1, R3, R8, R10, R11
    output = tmp_path / "demo"
    subprocess.run(
        [sys.executable, "-m", "clinicops", "--output", str(output), "--seed", "42"],
        check=True,
        capture_output=True,
        text=True,
    )
    first = (output / "dataset.json").read_bytes()
    metadata = json.loads((output / "metadata.json").read_text())
    assert metadata["origin"] == "synthetic" and metadata["config"]["seed"] == 42
    assert (output / "evaluation.csv").exists()
    with duckdb.connect(str(output / "clinicops.duckdb"), read_only=True) as connection:
        assert connection.execute("SELECT count(*) FROM daily_metrics").fetchone()[0] > 0
    subprocess.run(
        [sys.executable, "-m", "clinicops", "--output", str(output), "--seed", "42"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert (output / "dataset.json").read_bytes() == first
