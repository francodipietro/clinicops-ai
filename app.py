"""Local, synthetic-only decision-support demonstration."""

from datetime import timedelta

import streamlit as st

from clinicops.analytics import daily_metrics
from clinicops.forecast import evaluate, forecast_for_date
from clinicops.i18n import TEXT
from clinicops.synthetic import GenerationConfig, generate, validate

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


st.title("ClinicOps AI")
st.caption(t["caption"])
st.info(t["notice"])


@st.cache_data(show_spinner=False)
def prepare(seed: int):
    dataset = generate(GenerationConfig(seed=seed))
    validate(dataset)
    metrics = daily_metrics(dataset)
    evaluation = evaluate(metrics)
    return dataset["metadata"], metrics, evaluation


seed = st.sidebar.number_input(t["seed"], min_value=0, value=42, step=1, key="seed")
metadata, metrics, evaluation = prepare(seed)
specialties = sorted(metrics["specialty"].unique())
selected = st.sidebar.multiselect(
    t["specialties"],
    specialties,
    default=specialties,
    format_func=lambda name: specialty_names.get(name, name),
    key="specialties",
)
minimum_date, maximum_date = metrics["date"].min(), metrics["date"].max()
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
view = metrics[
    metrics["specialty"].isin(selected) & metrics["date"].between(date_window[0], date_window[1])
]
st.sidebar.caption(f"{t['generator']} {metadata['generator_version']} · {t['seed_label']} {seed}")
if view.empty:
    st.warning(t["empty"])
    st.stop()

history, planning, evaluation_tab, assumptions = st.tabs(t["tabs"])
with history:
    st.subheader(t["history_title"])
    st.caption(t["history_caption"])
    booked = view["booked"].sum()
    resolved = booked - view["unresolved"].sum()
    cap = view["capacity_minutes"].sum()
    a, b, c = st.columns(3)
    a.metric(t["bookings_metric"], f"{int(booked):,}")
    b.metric(
        t["no_show_metric"],
        f"{view['no_show'].sum() / resolved:.1%}" if resolved else t["unavailable"],
    )
    c.metric(
        t["utilization_metric"],
        f"{view['booked_minutes'].sum() / cap:.1%}" if cap else t["unavailable"],
    )
    summary = view.groupby("specialty", as_index=False)[
        [
            "booked",
            "attended",
            "no_show",
            "canceled",
            "rescheduled",
            "unresolved",
            "capacity_minutes",
            "booked_minutes",
        ]
    ].sum()
    resolved_by_specialty = (summary["booked"] - summary["unresolved"]).replace(0, float("nan"))
    for status in ("attended", "no_show", "canceled", "rescheduled"):
        summary[f"{status}_rate"] = summary[status] / resolved_by_specialty
    summary["utilization"] = summary["booked_minutes"] / summary["capacity_minutes"].replace(
        0, float("nan")
    )
    st.dataframe(localized(summary), hide_index=True, width="stretch")
    timeline = (
        view.groupby("date")[["booked", "no_show"]]
        .sum()
        .rename(columns=columns)
        .rename_axis(columns["date"])
    )
    st.line_chart(timeline)
with planning:
    st.subheader(t["planning_title"])
    st.caption(t["planning_caption"])
    forecasts = evaluation.predictions[evaluation.predictions["specialty"].isin(selected)]
    dates = sorted(forecasts["date"].dt.date.unique())
    if not dates:
        st.warning(t["no_forecasts"])
    else:
        chosen_date = st.selectbox(t["appointment_date"], dates, key="appointment_date")
        st.caption(
            f"{t['cutoff']}: {(chosen_date - timedelta(days=1)).isoformat()} 12:00 America/Argentina/Buenos_Aires."
        )
        cols = ["specialty", "booked", "prediction", "lower", "upper"]
        requested = forecast_for_date(metrics, chosen_date)
        shown = requested[requested["specialty"].isin(selected)][cols]
        st.dataframe(localized(shown), hide_index=True, width="stretch")
        st.caption(t["missing"])
with evaluation_tab:
    st.subheader(t["evaluation_title"])
    st.write(
        f"{t['selected']}: **{t[evaluation.selected_model]}**. {t['training_end']} {evaluation.training_end}; {t['calibration_end']} {evaluation.calibration_end}."
    )
    st.dataframe(
        localized(evaluation.summary[evaluation.summary["specialty"].isin(selected)]),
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
