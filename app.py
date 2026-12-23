"""Local synthetic operations dashboard; all operational data comes from the API."""

from datetime import timedelta

import pandas as pd
import streamlit as st

from clinicops.dashboard_api import (
    APIUnavailable,
    canonical_specialties,
    request,
    specialty_query,
    user_error_key,
)
from clinicops.i18n import TEXT

st.set_page_config(page_title="ClinicOps AI", page_icon="◉", layout="wide")
language = st.radio(
    "Idioma / Language",
    ["es", "en"],
    format_func=lambda code: {"es": "Español", "en": "English"}[code],
    horizontal=True,
    key="language",
)
t = TEXT[language]
columns = t["columns"]
specialty_names = t["specialty_names"]


def localized(frame):
    result = frame.copy()
    if "specialty" in result:
        result["specialty"] = result["specialty"].map(specialty_names).fillna(result["specialty"])
    return result.rename(columns=columns)


def prepare(seed: int):
    metadata = request("POST", "/datasets", json={"seed": seed})
    dataset_id = str(metadata["dataset"]["dataset_id"])
    metrics = request("GET", f"/datasets/{dataset_id}/metrics")
    evaluation = request("GET", f"/datasets/{dataset_id}/evaluation")
    return metadata, metrics, evaluation


def filtered_metrics(dataset_id: str, start: str, end: str, specialties: tuple[str, ...]):
    params = [("start_date", start), ("end_date", end)] + specialty_query(specialties)
    return request("GET", f"/datasets/{dataset_id}/metrics", params=params)


def forecast(dataset_id: str, target_date: str, specialties: tuple[str, ...]):
    params = [("date", target_date)] + specialty_query(specialties)
    return request("GET", f"/datasets/{dataset_id}/forecasts", params=params)


st.title("ClinicOps AI")
st.caption(t["caption"])
st.info(t["notice"])
seed = st.sidebar.number_input(
    t["seed"], min_value=0, max_value=2147483647, value=42, step=1, key="seed"
)
try:
    request("GET", "/health")
    dataset_response, all_metrics, evaluation = prepare(seed)
except APIUnavailable as exc:
    st.error(t[user_error_key(exc)])
    st.stop()
metadata = dataset_response["dataset"]
dataset_id = str(metadata["dataset_id"])
specialties = sorted(dataset_response["specialties"])
default_specialties = specialties
if "specialties" in st.session_state:
    try:
        previous = st.session_state["specialties"]
        normalized = list(canonical_specialties(previous))
        if normalized != list(previous):
            st.session_state["specialties"] = normalized
        default_specialties = None
    except ValueError:
        st.error(t["invalid_specialty"])
        st.stop()
selected = st.sidebar.multiselect(
    t["specialties"],
    specialties,
    default=default_specialties,
    format_func=lambda name: specialty_names.get(name, name),
    key="specialties",
)
try:
    selected = list(canonical_specialties(selected))
except ValueError:
    st.error(t["invalid_specialty"])
    st.stop()
minimum_date = pd.Timestamp(dataset_response["start_date"]).date()
maximum_date = pd.Timestamp(dataset_response["end_date"]).date()
date_window = st.sidebar.date_input(
    t["dates"],
    (minimum_date, maximum_date),
    min_value=minimum_date,
    max_value=maximum_date,
    key="dates",
)
if len(date_window) != 2:
    st.info(t["choose_dates"])
    st.stop()
st.sidebar.caption(f"{t['generator']} {metadata['generator_version']} · {t['seed_label']} {seed}")
if not selected:
    st.warning(t["empty"])
    st.stop()
try:
    data = filtered_metrics(
        dataset_id, date_window[0].isoformat(), date_window[1].isoformat(), tuple(selected)
    )
except APIUnavailable as exc:
    st.error(t[user_error_key(exc)])
    st.stop()
if not data["rows"]:
    st.warning(t["empty"])
    st.stop()

history, planning, evaluation_tab, assumptions = st.tabs(t["tabs"])
with history:
    st.subheader(t["history_title"])
    st.caption(t["history_caption"])
    totals = data["totals"]
    a, b, c = st.columns(3)
    a.metric(t["bookings_metric"], f"{totals['booked']:,}")
    b.metric(
        t["no_show_metric"],
        f"{totals['no_show_rate']:.1%}" if totals["no_show_rate"] is not None else t["unavailable"],
    )
    c.metric(
        t["utilization_metric"],
        f"{totals['utilization']:.1%}" if totals["utilization"] is not None else t["unavailable"],
    )
    st.dataframe(localized(pd.DataFrame(data["summary"])), hide_index=True, width="stretch")
    timeline = (
        pd.DataFrame(data["timeline"])
        .set_index("date")
        .rename(columns=columns)
        .rename_axis(columns["date"])
    )
    st.line_chart(timeline)
with planning:
    st.subheader(t["planning_title"])
    st.caption(t["planning_caption"])
    # The dates and booking counts are supplied by the API; this is only UI selection.
    available = pd.DataFrame(all_metrics["rows"])
    eligible = available[
        (available["specialty"].isin(selected))
        & (available["booked"] > 0)
        & (available["date"] >= evaluation["calibration_end_exclusive"])
    ]
    dates = sorted(pd.to_datetime(eligible["date"]).dt.date.unique())
    if not dates:
        st.warning(t["no_forecasts"])
    else:
        chosen_date = st.selectbox(t["appointment_date"], dates, key="appointment_date")
        st.caption(
            f"{t['cutoff']}: {(chosen_date - timedelta(days=1)).isoformat()} 12:00 America/Argentina/Buenos_Aires."
        )
        try:
            data_forecast = forecast(dataset_id, chosen_date.isoformat(), tuple(selected))
        except APIUnavailable as exc:
            st.error(t[user_error_key(exc)])
            st.stop()
        cols = ["specialty", "booked", "prediction", "lower", "upper"]
        shown = pd.DataFrame(data_forecast["rows"], columns=cols)
        st.dataframe(localized(shown), hide_index=True, width="stretch")
        st.caption(t["missing"])
with evaluation_tab:
    st.subheader(t["evaluation_title"])
    st.write(
        f"{t['selected']}: **{t[evaluation['selected_model']]}**. {t['training_end']} {evaluation['training_end_exclusive']}; {t['calibration_end']} {evaluation['calibration_end_exclusive']}."
    )
    evaluation_frame = pd.DataFrame(evaluation["rows"])
    st.dataframe(
        localized(evaluation_frame[evaluation_frame["specialty"].isin(selected)]),
        hide_index=True,
        width="stretch",
    )
    st.caption(t["evaluation_caption"])
with assumptions:
    st.subheader(t["assumptions_title"])
    st.caption(t["metadata_caption"])
    st.write(f"**{t['metadata']}**")
    config = {columns[key]: value for key, value in metadata["config"].items()}
    config[columns["generator_version"]] = metadata["generator_version"]
    config[columns["origin"]] = t["synthetic"]
    st.json(config)
    st.write(t["assumptions_text"])
    st.write(t["local_text"])
