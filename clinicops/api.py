"""Versioned local API for synthetic operational datasets."""

import json
from datetime import date, datetime, time, timedelta
from typing import Annotated, Literal
from uuid import UUID

import pandas as pd
import psycopg
from fastapi import FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt
from starlette.exceptions import HTTPException as StarletteHTTPException

from clinicops.analytics import daily_metrics
from clinicops.forecast import evaluate, forecast_for_date
from clinicops.laboratory import LabConfig, compare
from clinicops.store import DatasetLimitReached, connect, create_or_reuse, read_dataset
from clinicops.synthetic import SPECIALTIES, TIMEZONE
from clinicops.turnaround import TurnaroundConfig, compare_turnaround
from clinicops.weekly_forecast import evaluate_weekly

ERROR_SCHEMA = {
    "description": "A documented request or service error.",
    "content": {
        "application/json": {
            "schema": {
                "type": "object",
                "required": ["error"],
                "properties": {
                    "error": {
                        "type": "object",
                        "required": ["code", "message"],
                        "properties": {"code": {"type": "string"}, "message": {"type": "string"}},
                    }
                },
            }
        }
    },
}
app = FastAPI(
    title="ClinicOps AI API",
    version="1.0.0",
    responses={
        404: ERROR_SCHEMA,
        409: ERROR_SCHEMA,
        411: ERROR_SCHEMA,
        413: ERROR_SCHEMA,
        422: ERROR_SCHEMA,
        503: ERROR_SCHEMA,
    },
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8501", "http://localhost:8501"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class SeedRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: StrictInt = Field(ge=0, le=2147483647)


class LaboratoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: StrictInt = Field(default=42, ge=0, le=2147483647)
    start_date: date = Field(default=date(2025, 4, 1), ge=date(1900, 1, 29), le=date(2099, 12, 1))
    days: StrictInt = Field(default=30, ge=1, le=30)
    replications: StrictInt = Field(default=30, ge=1, le=30)
    qualified: bool = True
    available: bool = True


class TurnaroundRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: StrictInt = Field(default=42, ge=0, le=2147483647)
    start_date: date = Field(default=date(2025, 4, 1), ge=date(1900, 1, 29), le=date(2099, 12, 1))
    days: StrictInt = Field(default=30, ge=1, le=30)
    replications: StrictInt = Field(default=30, ge=1, le=30)
    courier_available: StrictBool = True


class TurnaroundStatistics(BaseModel):
    count: int
    mean: float | None
    p05: float | None
    p95: float | None


class TurnaroundMetric(BaseModel):
    baseline: TurnaroundStatistics
    alternative: TurnaroundStatistics
    difference: TurnaroundStatistics


class TurnaroundResponse(BaseModel):
    origin: Literal["synthetic"]
    version: str
    collection_version: str
    config: dict
    cohort_end_exclusive: date
    followup_end_exclusive: date
    feasible: bool
    metrics: dict[str, TurnaroundMetric]


class GenerationConfiguration(BaseModel):
    start_date: date
    end_date: date
    seed: int
    booking_probability: float
    no_show_probability: float
    cancellation_probability: float
    absence_probability: float
    reschedule_probability: float


class Provenance(BaseModel):
    dataset_id: UUID
    origin: Literal["synthetic"]
    generator_version: str
    config: GenerationConfiguration


class DatasetResponse(BaseModel):
    dataset: Provenance
    specialties: list[str]
    start_date: date
    end_date: date


class MetricSummary(BaseModel):
    specialty: str
    booked: int
    attended: int
    no_show: int
    canceled: int
    rescheduled: int
    unresolved: int
    capacity_minutes: float
    booked_minutes: float
    attended_rate: float | None
    no_show_rate: float | None
    canceled_rate: float | None
    rescheduled_rate: float | None
    utilization: float | None


class MetricRow(MetricSummary):
    date: date


class TimelineRow(BaseModel):
    date: date
    booked: int
    no_show: int


class MetricTotals(BaseModel):
    booked: int
    no_show_rate: float | None
    utilization: float | None


class ForecastRow(BaseModel):
    date: date
    specialty: str
    booked: int
    prediction: float | None
    lower: float | None
    upper: float | None
    reason: str | None


class EvaluationRow(BaseModel):
    specialty: str
    specialty_days: int
    bookings: int
    baseline_mae: float | None
    alternative_mae: float | None
    signed_error: float | None
    interval_days: int
    coverage: float | None
    interval_width: float | None
    canceled: int
    rescheduled: int


class MetricsResponse(BaseModel):
    dataset: Provenance
    units: dict[str, str]
    rows: list[MetricRow]
    summary: list[MetricSummary]
    timeline: list[TimelineRow]
    totals: MetricTotals


class ForecastResponse(BaseModel):
    dataset: Provenance
    units: dict[str, str]
    rows: list[ForecastRow]
    cutoff: datetime


class EvaluationResponse(BaseModel):
    dataset: Provenance
    units: dict[str, str]
    rows: list[EvaluationRow]
    selected_model: str
    training_end_exclusive: date
    calibration_end_exclusive: date


class WeeklyErrorStatistics(BaseModel):
    count: int
    mae: float | None
    signed_error: float | None


class WeeklyForecastRow(BaseModel):
    week_start: date
    week_end: date
    issue: datetime
    specialty: str
    booked_at_issue: int
    observed: int
    baseline: float | None
    alternative: float | None
    prediction: float | None
    lower: float | None
    upper: float | None
    fallback: bool
    reason: str | None
    interval_reason: str | None


class WeeklyEvaluationRow(BaseModel):
    specialty: str
    training_weeks: int
    calibration_weeks: int
    baseline: WeeklyErrorStatistics
    alternative: WeeklyErrorStatistics
    selected: WeeklyErrorStatistics
    interval_count: int
    coverage: float | None
    mean_width: float | None


class WeeklyForecastResponse(BaseModel):
    dataset: Provenance
    model_version: str
    forecast_config: dict = Field(alias="model_config")
    selected_model: Literal["baseline", "alternative"]
    selection_count: int
    selection_baseline_mae: float | None
    selection_alternative_mae: float | None
    rows: list[WeeklyForecastRow]
    evaluation: list[WeeklyEvaluationRow]


class APIProblem(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


@app.exception_handler(APIProblem)
async def api_problem_handler(request: Request, exc: APIProblem):
    return JSONResponse(
        status_code=exc.status, content={"error": {"code": exc.code, "message": exc.message}}
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": {"code": "invalid_request", "message": "Request parameters are invalid."}
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "not_found" if exc.status_code == 404 else "http_error",
                "message": "Resource not found." if exc.status_code == 404 else "Request failed.",
            }
        },
    )


@app.middleware("http")
async def limit_request_body(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH"}:
        length = request.headers.get("content-length")
        if length is None or not length.isdigit():
            return JSONResponse(
                status_code=411,
                content={
                    "error": {
                        "code": "length_required",
                        "message": "A valid content length is required.",
                    }
                },
            )
        if int(length) > 4096:
            return JSONResponse(
                status_code=413,
                content={
                    "error": {"code": "request_too_large", "message": "Request body is too large."}
                },
            )
    return await call_next(request)


@app.exception_handler(psycopg.Error)
async def database_error_handler(request: Request, exc: psycopg.Error):
    return JSONResponse(
        status_code=503,
        content={
            "error": {"code": "database_unavailable", "message": "The database is unavailable."}
        },
    )


def _params(request: Request, allowed: set[str]):
    unexpected = set(request.query_params.keys()) - allowed
    if unexpected:
        raise APIProblem(422, "invalid_request", "Unsupported query parameter.")
    for key in allowed - {"specialty"}:
        if len(request.query_params.getlist(key)) > 1:
            raise APIProblem(422, "invalid_request", "Repeated scalar query parameter.")


def _dataset(dataset_id: UUID):
    dataset = read_dataset(str(dataset_id))
    if dataset is None:
        raise APIProblem(404, "dataset_not_found", "Dataset not found.")
    return dataset


def _specialties(items: list[str] | None):
    if items and any(value not in SPECIALTIES for value in items):
        raise APIProblem(422, "invalid_specialty", "Unknown specialty.")
    return items or list(SPECIALTIES)


def _bounds(dataset, start: date | None, end: date | None):
    first = date.fromisoformat(dataset["metadata"]["config"]["start_date"])
    last = date.fromisoformat(dataset["metadata"]["config"]["end_date"])
    start, end = start or first, end or last
    if start < first or end > last or start > end:
        raise APIProblem(422, "invalid_date_range", "Dates must be ordered and within the dataset.")
    return start, end


def _rows(frame: pd.DataFrame):
    frame = frame.copy()
    if "date" in frame:
        frame["date"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
    return json.loads(frame.to_json(orient="records", double_precision=15))


def _dataset_response(dataset):
    config = dataset["metadata"]["config"]
    return {
        "dataset": dataset["metadata"],
        "specialties": list(SPECIALTIES),
        "start_date": config["start_date"],
        "end_date": config["end_date"],
    }


@app.get("/api/v1/health")
def health(request: Request):
    _params(request, set())
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT to_regclass('public.datasets') AS table_name")
        if cursor.fetchone()["table_name"] is None:
            raise APIProblem(503, "database_unavailable", "The database schema is not ready.")
        cursor.execute("SELECT version_num FROM alembic_version")
        version = cursor.fetchone()
        if version is None or version["version_num"] != "0003":
            raise APIProblem(503, "database_unavailable", "The database schema is not ready.")
    return {"status": "ok"}


@app.post("/api/v1/laboratory/comparisons")
def laboratory_comparison(body: LaboratoryRequest, request: Request):
    """Run a bounded, isolated comparison of synthetic laboratory queues."""
    _params(request, set())
    return compare(LabConfig(**body.model_dump()))


@app.post("/api/v1/laboratory/turnaround-comparisons", response_model=TurnaroundResponse)
def laboratory_turnaround(body: TurnaroundRequest, request: Request):
    """Run a bounded, paired synthetic result-availability comparison."""
    _params(request, set())
    return compare_turnaround(TurnaroundConfig(**body.model_dump()))


@app.post(
    "/api/v1/datasets",
    response_model=DatasetResponse,
    status_code=201,
    responses={200: {"model": DatasetResponse}},
)
def create_dataset(body: SeedRequest, request: Request, response: Response):
    _params(request, set())
    try:
        dataset_id, created = create_or_reuse(body.seed)
    except DatasetLimitReached:
        raise APIProblem(
            409, "dataset_limit_reached", "The retained dataset limit has been reached."
        ) from None
    response.status_code = 201 if created else 200
    return _dataset_response(_dataset(UUID(dataset_id)))


@app.get("/api/v1/datasets/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: UUID, request: Request):
    _params(request, set())
    return _dataset_response(_dataset(dataset_id))


@app.get(
    "/api/v1/datasets/{dataset_id}/weekly-booking-forecasts", response_model=WeeklyForecastResponse
)
def weekly_booking_forecasts(dataset_id: UUID, request: Request):
    """Retrospective, bounded weekly forecasts with an untouched temporal test."""
    _params(request, set())
    return evaluate_weekly(_dataset(dataset_id))


@app.get("/api/v1/datasets/{dataset_id}/metrics", response_model=MetricsResponse)
def metrics(
    dataset_id: UUID,
    request: Request,
    start_date: date | None = None,
    end_date: date | None = None,
    specialty: Annotated[list[str] | None, Query()] = None,
):
    _params(request, {"start_date", "end_date", "specialty"})
    dataset = _dataset(dataset_id)
    start, end = _bounds(dataset, start_date, end_date)
    selected = _specialties(specialty)
    frame = daily_metrics(dataset)
    frame = frame[frame["date"].between(start, end) & frame["specialty"].isin(selected)]
    counts = [
        "booked",
        "attended",
        "no_show",
        "canceled",
        "rescheduled",
        "unresolved",
        "capacity_minutes",
        "booked_minutes",
    ]
    summary = frame.groupby("specialty", as_index=False)[counts].sum()
    resolved = (summary["booked"] - summary["unresolved"]).replace(0, float("nan"))
    for status in ("attended", "no_show", "canceled", "rescheduled"):
        summary[f"{status}_rate"] = summary[status] / resolved
    summary["utilization"] = summary["booked_minutes"] / summary["capacity_minutes"].replace(
        0, float("nan")
    )
    timeline = frame.groupby("date", as_index=False)[["booked", "no_show"]].sum()
    booked = int(frame["booked"].sum())
    resolved_count = booked - int(frame["unresolved"].sum())
    capacity = float(frame["capacity_minutes"].sum())
    totals = {
        "booked": booked,
        "no_show_rate": float(frame["no_show"].sum() / resolved_count) if resolved_count else None,
        "utilization": float(frame["booked_minutes"].sum() / capacity) if capacity else None,
    }
    return {
        "dataset": dataset["metadata"],
        "units": {"capacity_minutes": "minutes", "booked_minutes": "minutes", "rates": "fraction"},
        "rows": _rows(frame),
        "summary": _rows(summary),
        "timeline": _rows(timeline),
        "totals": totals,
    }


@app.get("/api/v1/datasets/{dataset_id}/forecasts", response_model=ForecastResponse)
def forecasts(
    dataset_id: UUID,
    request: Request,
    date: date,
    specialty: Annotated[list[str] | None, Query()] = None,
):
    _params(request, {"date", "specialty"})
    dataset = _dataset(dataset_id)
    _bounds(dataset, date, date)
    selected = _specialties(specialty)
    try:
        frame = forecast_for_date(daily_metrics(dataset), date)
    except ValueError:
        raise APIProblem(
            422,
            "insufficient_history",
            "The forecast date does not have sufficient historical periods.",
        ) from None
    frame = frame[frame["specialty"].isin(selected)]
    rows = _rows(frame)
    for row in rows:
        row["reason"] = (
            "insufficient_history"
            if row["prediction"] is None or row["lower"] is None or row["upper"] is None
            else None
        )
    return {
        "dataset": dataset["metadata"],
        "units": {"prediction": "appointments", "interval": "appointments"},
        "cutoff": datetime.combine(date - timedelta(days=1), time(12), TIMEZONE),
        "rows": rows,
    }


@app.get("/api/v1/datasets/{dataset_id}/evaluation", response_model=EvaluationResponse)
def evaluation(
    dataset_id: UUID, request: Request, specialty: Annotated[list[str] | None, Query()] = None
):
    _params(request, {"specialty"})
    dataset = _dataset(dataset_id)
    selected = _specialties(specialty)
    result = evaluate(daily_metrics(dataset))
    return {
        "dataset": dataset["metadata"],
        "units": {
            "mae": "appointments_per_specialty_day",
            "coverage": "fraction",
            "interval_width": "appointments",
        },
        "selected_model": result.selected_model,
        "training_end_exclusive": result.training_end,
        "calibration_end_exclusive": result.calibration_end,
        "rows": _rows(result.summary[result.summary["specialty"].isin(selected)]),
    }
