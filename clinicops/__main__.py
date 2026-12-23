"""Generate and evaluate the reproducible synthetic demonstration."""

import argparse
import json
import platform
from importlib.metadata import version
from pathlib import Path

import duckdb
import pandas as pd

from clinicops.analytics import daily_metrics
from clinicops.forecast import evaluate
from clinicops.synthetic import GenerationConfig, generate, validate


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the ClinicOps synthetic demonstration")
    parser.add_argument(
        "--output", default="demo-output", help="Output directory for synthetic artifacts"
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    dataset = generate(GenerationConfig(seed=args.seed))
    validate(dataset)
    metrics = daily_metrics(dataset)
    evaluation = evaluate(metrics)
    (output / "dataset.json").write_text(json.dumps(dataset, sort_keys=True), encoding="utf-8")
    (output / "metadata.json").write_text(
        json.dumps(dataset["metadata"], indent=2, sort_keys=True), encoding="utf-8"
    )
    experiment = {
        "data": dataset["metadata"],
        "selected_model": evaluation.selected_model,
        "training_end_exclusive": evaluation.training_end,
        "calibration_end_exclusive": evaluation.calibration_end,
        "interval": "nominal 80% empirical specialty calibration residuals",
        "baseline": "(no-shows + 1) / (bookings + 2) by specialty",
        "alternative": "PoissonRegressor alpha=1.0 max_iter=1000",
        "selection": "calibration mean absolute count error",
        "python": platform.python_version(),
        "dependencies": {
            name: version(name) for name in ("numpy", "pandas", "scikit-learn", "duckdb")
        },
    }
    (output / "experiment.json").write_text(
        json.dumps(experiment, indent=2, sort_keys=True), encoding="utf-8"
    )
    evaluation.summary.to_csv(output / "evaluation.csv", index=False)
    evaluation.predictions.to_csv(output / "forecast_evaluation.csv", index=False)
    with duckdb.connect(str(output / "clinicops.duckdb")) as connection:
        connection.register("sessions_frame", pd.DataFrame(dataset["sessions"]))
        connection.register("appointments_frame", pd.DataFrame(dataset["appointments"]))
        connection.register("metrics_frame", metrics)
        connection.execute("CREATE OR REPLACE TABLE sessions AS SELECT * FROM sessions_frame")
        connection.execute(
            "CREATE OR REPLACE TABLE appointments AS SELECT * FROM appointments_frame"
        )
        connection.execute("CREATE OR REPLACE TABLE daily_metrics AS SELECT * FROM metrics_frame")
    print(
        f"Synthetic demonstration written to {output}; selected model: {evaluation.selected_model}"
    )
    print(evaluation.summary.to_string(index=False))


if __name__ == "__main__":
    main()
