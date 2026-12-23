import numpy as np
import pandas as pd

from clinicops.forecast import evaluate


def test_temporal_evaluation_and_baseline():
    # spec001:R6, R8
    dates = pd.date_range("2024-01-01", "2025-06-30", freq="D")
    frame = pd.DataFrame(
        {
            "date": dates,
            "specialty": "Cardiology",
            "booked": 10,
            "no_show": [i % 4 for i in range(len(dates))],
            "canceled": 1,
            "rescheduled": 0,
        }
    )
    result = evaluate(frame)
    assert result.training_end == "2025-01-01"
    assert result.calibration_end == "2025-04-01"
    assert result.predictions["date"].min() == pd.Timestamp("2025-04-01")
    assert (result.predictions["lower"] >= 0).all()
    assert (result.predictions["upper"] <= 10).all()
    altered = frame.copy()
    altered.loc[altered["date"] >= "2025-04-01", "no_show"] = 9
    after = evaluate(altered)
    assert after.selected_model == result.selected_model
    np.testing.assert_allclose(result.predictions["prediction"], after.predictions["prediction"])
    np.testing.assert_allclose(result.predictions["lower"], after.predictions["lower"])
    np.testing.assert_allclose(result.predictions["upper"], after.predictions["upper"])


def test_forecast_aggregate_and_interval():
    # spec001:R6, R8
    dates = pd.date_range("2024-01-01", "2025-06-30", freq="D")
    frame = pd.DataFrame(
        {
            "date": dates,
            "specialty": "Cardiology",
            "booked": 10,
            "no_show": 2,
            "canceled": 1,
            "rescheduled": 0,
        }
    )
    result = evaluate(frame)
    # The baseline is a beta-smoothed rate, evaluated independently on the training window.
    training_count = len(frame[frame["date"] < "2025-01-01"])
    expected = 10 * (training_count * 2 + 1) / (training_count * 10 + 2)
    np.testing.assert_allclose(result.predictions["baseline"], expected)
    assert (result.predictions["lower"] <= result.predictions["upper"]).all()
    assert result.summary.iloc[0]["canceled"] == len(result.predictions)


def test_future_forecast_excludes_unknown_and_later_outcomes():
    # spec001:R6, R7
    from clinicops.forecast import forecast_for_date

    dates = pd.date_range("2024-01-01", "2025-07-07", freq="D")
    data = pd.DataFrame(
        {
            "date": dates,
            "specialty": "Cardiology",
            "booked": 10,
            "no_show": [i % 3 for i in range(len(dates))],
            "canceled": 0,
            "rescheduled": 0,
            "unresolved": 0,
        }
    )
    target = pd.Timestamp("2025-07-07")
    first = forecast_for_date(data, target)
    data.loc[data["date"] == target, ["no_show", "unresolved"]] = [0, 10]
    second = forecast_for_date(data, target)
    pd.testing.assert_frame_equal(first, second)
    assert list(first.columns) == ["date", "specialty", "booked", "prediction", "lower", "upper"]
