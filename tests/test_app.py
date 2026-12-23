from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_planning_view_labels_and_empty_states():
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


def test_interface_language_switch():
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
