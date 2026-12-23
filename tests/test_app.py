from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_planning_view_labels_and_empty_states(api_server):
    # spec001:R9, R11
    app = AppTest.from_file(
        Path(__file__).resolve().parent.parent / "app.py", default_timeout=60
    ).run()
    assert not app.exception
    assert [tab.label for tab in app.tabs] == [
        "Actividad histórica",
        "Pronósticos para planificación",
        "Evaluación del modelo",
        "Supuestos",
    ]
    assert "retrospectivos" in app.tabs[1].subheader[0].value
    assert all(
        "appointment_id" not in table.value.columns and "patient_id" not in table.value.columns
        for table in app.dataframe
    )
    app.sidebar.multiselect[0].set_value([]).run()
    assert not app.exception
    assert app.warning


def test_interface_language_switch(api_server):
    # spec001:R12
    app = AppTest.from_file(
        Path(__file__).resolve().parent.parent / "app.py", default_timeout=60
    ).run()
    assert not app.exception
    assert app.radio[0].value == "es"
    assert app.tabs[0].label == "Actividad histórica"
    assert "Especialidad" in app.dataframe[0].value.columns
    assert "Cardiología" in app.dataframe[0].value["Especialidad"].values
    app.sidebar.multiselect[0].set_value(["Cardiology"]).run()
    app.radio[0].set_value("en").run()
    assert not app.exception
    assert app.tabs[0].label == "Historical operations"
    assert "Specialty" in app.dataframe[0].value.columns
    assert list(app.dataframe[0].value["Specialty"]) == ["Cardiology"]
    assert "Expected no-shows" in app.dataframe[1].value.columns
    app.radio[0].set_value("es").run()
    assert app.tabs[0].label == "Actividad histórica"
    assert list(app.dataframe[0].value["Especialidad"]) == ["Cardiología"]
    assert "Ausencias esperadas" in app.dataframe[1].value.columns


def test_default_light_theme():
    # spec001:R13
    import tomllib

    with (Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml").open("rb") as file:
        assert tomllib.load(file)["theme"]["base"] == "light"


def test_language_round_trip_keeps_canonical_specialty_ids(api_server):
    # spec002:R4 — A localized widget value must never reach the API as an identifier.
    app = AppTest.from_file(
        Path(__file__).resolve().parent.parent / "app.py", default_timeout=60
    ).run()
    assert not app.error and not app.exception
    # Streamlit can retain displayed labels in widget state after a browser language change.
    app.session_state["specialties"] = ["Cardiología"]
    app.radio[0].set_value("en").run()
    assert not app.error and not app.exception
    assert list(app.dataframe[0].value["Specialty"]) == ["Cardiology"]
    app.session_state["specialties"] = ["Cardiology"]
    app.radio[0].set_value("es").run()
    assert not app.error and not app.exception
    assert list(app.dataframe[0].value["Especialidad"]) == ["Cardiología"]


def test_browser_language_event_keeps_specialty_selection(api_server):
    # spec002:R4 — A language change may submit labels rendered in the previous language.
    app = AppTest.from_file(
        Path(__file__).resolve().parent.parent / "app.py", default_timeout=60
    ).run()
    assert not app.error and not app.exception
    # The multiselect serializes the Spanish display label in the same frontend event.
    app.sidebar.multiselect[0].set_value(["Cardiology"])
    app.radio[0].set_value("en").run()
    assert not app.error and not app.exception
    assert list(app.dataframe[0].value["Specialty"]) == ["Cardiology"]
    # Reverse direction: an English display label is sent during the Spanish rerun.
    app.sidebar.multiselect[0].set_value(["Cardiology"])
    app.radio[0].set_value("es").run()
    assert not app.error and not app.exception
    assert list(app.dataframe[0].value["Especialidad"]) == ["Cardiología"]
