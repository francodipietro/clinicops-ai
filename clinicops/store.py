"""Atomic PostgreSQL storage for immutable synthetic datasets."""

import json
import os
import uuid
from dataclasses import asdict
from datetime import datetime

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from clinicops.synthetic import GENERATOR_VERSION, GenerationConfig, generate, validate

DEFAULT_DATABASE_URL = "postgresql://clinicops:clinicops_local_only@127.0.0.1:55432/clinicops"


class DatasetLimitReached(Exception):
    pass


def connect():
    return psycopg.connect(
        os.environ.get("CLINICOPS_DATABASE_URL", DEFAULT_DATABASE_URL), row_factory=dict_row
    )


def dataset_identity(seed: int):
    config = asdict(GenerationConfig(seed=seed))
    config["start_date"] = config["start_date"].isoformat()
    config["end_date"] = config["end_date"].isoformat()
    key = json.dumps(
        {"generator_version": GENERATOR_VERSION, "config": config},
        sort_keys=True,
        separators=(",", ":"),
    )
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "clinicops-dataset:" + key)), key, config


def create_or_reuse(seed: int):
    dataset_id, key, config = dataset_identity(seed)
    maximum = int(os.environ.get("CLINICOPS_MAX_DATASETS", "20"))
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", (739145260,))
        cursor.execute("SELECT id FROM datasets WHERE identity_key = %s", (key,))
        if cursor.fetchone():
            return dataset_id, False
        cursor.execute("SELECT count(*) AS n FROM datasets")
        if cursor.fetchone()["n"] >= maximum:
            raise DatasetLimitReached()
        dataset = generate(GenerationConfig(seed=seed))
        validate(dataset)
        cursor.execute(
            "INSERT INTO datasets(id, identity_key, origin, generator_version, config) VALUES (%s, %s, 'synthetic', %s, %s)",
            (dataset_id, key, GENERATOR_VERSION, Jsonb(config)),
        )
        with cursor.copy(
            "COPY sessions (dataset_id, id, starts_at, ends_at, payload) FROM STDIN"
        ) as copy:
            for row in dataset["sessions"]:
                copy.write_row(
                    (
                        dataset_id,
                        row["id"],
                        datetime.fromisoformat(row["start"]),
                        datetime.fromisoformat(row["end"]),
                        Jsonb(row),
                    )
                )
        with cursor.copy(
            "COPY appointments (dataset_id, id, session_id, created_at, starts_at, ends_at, outcome, outcome_at, rescheduled_from, payload) FROM STDIN"
        ) as copy:
            for row in dataset["appointments"]:
                copy.write_row(
                    (
                        dataset_id,
                        row["id"],
                        row["session_id"],
                        datetime.fromisoformat(row["created_at"]),
                        datetime.fromisoformat(row["start"]),
                        datetime.fromisoformat(row["end"]),
                        row["outcome"],
                        datetime.fromisoformat(row["outcome_at"]) if row["outcome_at"] else None,
                        row.get("rescheduled_from"),
                        Jsonb(row),
                    )
                )
    return dataset_id, True


def read_dataset(dataset_id: str):
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT id, origin, generator_version, config FROM datasets WHERE id = %s",
            (dataset_id,),
        )
        meta = cursor.fetchone()
        if meta is None:
            return None
        cursor.execute(
            "SELECT payload FROM sessions WHERE dataset_id = %s ORDER BY id", (dataset_id,)
        )
        sessions = [row["payload"] for row in cursor.fetchall()]
        cursor.execute(
            "SELECT payload FROM appointments WHERE dataset_id = %s ORDER BY id", (dataset_id,)
        )
        appointments = [row["payload"] for row in cursor.fetchall()]
    return {
        "metadata": {
            "dataset_id": str(meta["id"]),
            "origin": meta["origin"],
            "generator_version": meta["generator_version"],
            "config": meta["config"],
        },
        "sessions": sessions,
        "appointments": appointments,
    }
