"""Prototype target construction for the proposed failure-horizon label."""

import numpy as np
import pandas as pd


def create_24h_failure_labels(
    df: pd.DataFrame,
    failures_df: pd.DataFrame,
    time_col: str = "prediction_time",
    machine_col: str = "machineID",
    failure_time_col: str = "datetime",
    horizon_hours: int = 24,
) -> pd.DataFrame:
    """Apply the proposed any-component target over ``(T, T + horizon]``.

    Rows without a fully observed future horizon remain unlabeled (``NaN``).
    This function implements a draft policy; it does not constitute team
    approval of the target or eligibility rules.
    """
    required_observations = {machine_col, time_col}
    required_failures = {machine_col, failure_time_col}
    if not required_observations.issubset(df.columns):
        raise ValueError(f"Observations must include {sorted(required_observations)}")
    if not required_failures.issubset(failures_df.columns):
        raise ValueError(f"Failures must include {sorted(required_failures)}")
    if not isinstance(horizon_hours, int) or isinstance(horizon_hours, bool) or horizon_hours <= 0:
        raise ValueError("horizon_hours must be a positive integer")

    out = df.copy().reset_index(drop=True)
    out[time_col] = pd.to_datetime(out[time_col])
    failures = failures_df[[machine_col, failure_time_col]].copy()
    failures[failure_time_col] = pd.to_datetime(failures[failure_time_col])
    key_cols = [machine_col, time_col]

    if out[key_cols].isna().any().any() or failures[[machine_col, failure_time_col]].isna().any().any():
        raise ValueError("Machine identifiers and timestamps must not be missing")
    if out.duplicated(key_cols).any():
        raise ValueError(f"Observations must be unique by {key_cols}")

    horizon = pd.Timedelta(hours=horizon_hours)
    last_observed = out.groupby(machine_col)[time_col].transform("max")
    complete_horizon = (last_observed - out[time_col]) >= horizon
    target = np.full(len(out), np.nan, dtype=float)
    target[complete_horizon.to_numpy()] = 0.0

    failures_by_machine = {
        machine: np.sort(group[failure_time_col].to_numpy(dtype="datetime64[ns]"))
        for machine, group in failures.groupby(machine_col, sort=False)
    }

    for machine, positions in out.groupby(machine_col, sort=False).indices.items():
        failure_times = failures_by_machine.get(machine)
        if failure_times is None or failure_times.size == 0:
            continue

        positions = np.asarray(positions)
        prediction_times = out.iloc[positions][time_col].to_numpy(dtype="datetime64[ns]")
        next_failure = np.searchsorted(failure_times, prediction_times, side="right")
        has_future_failure = next_failure < failure_times.size
        valid_positions = positions[complete_horizon.iloc[positions].to_numpy()]
        valid_next_failure = next_failure[complete_horizon.iloc[positions].to_numpy()]
        valid_prediction_times = prediction_times[complete_horizon.iloc[positions].to_numpy()]
        has_future_failure = has_future_failure[complete_horizon.iloc[positions].to_numpy()]

        positive = np.zeros(len(valid_positions), dtype=bool)
        positive[has_future_failure] = (
            failure_times[valid_next_failure[has_future_failure]]
            <= valid_prediction_times[has_future_failure] + horizon.to_timedelta64()
        )
        target[valid_positions[positive]] = 1.0

    out["target"] = target
    return out
