# ADR 0007: Point-in-time weekly booking forecasts

Status: accepted for spec006 implementation.

Use a four-week observed-history median as a transparent baseline and compare a regularized Poisson count model using specialty and bookings known at issue. Choose on chronological calibration MAE, default to the baseline on ties, and report an untouched test with empirically calibrated intervals and explicit label-availability gaps. This compares a simple historical rule with a statistical model using issue-time booking information without an additional forecasting service or infrastructure. The current generator does not measure unmet demand and lacks realistic seasonality; neither model nor synthetic evaluation establishes real-world usefulness.
