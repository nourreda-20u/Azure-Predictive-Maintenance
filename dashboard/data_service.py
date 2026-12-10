import sys
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.config import (
    COMPARISON_PATH,
    HOLDOUT_PATH,
    MODEL_PATH,
    SAMPLE_PATH,
    SRC_DIR,
)

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pm.trainer import load_artifact, predict_with_artifact


@st.cache_resource
def load_model_artifact(model_path: str = str(MODEL_PATH), mtime: float = 0.0):
    _ = mtime
    return load_artifact(model_path)


def validate_sample_df(df: pd.DataFrame, required_features: list[str]) -> pd.DataFrame:
    if df.empty:
        raise ValueError("Demo sample dataset is empty.")
    required_keys = {"machineID", "prediction_time"}
    missing_keys = sorted(required_keys - set(df.columns))
    if missing_keys:
        raise ValueError(f"Sample dataset missing key columns: {missing_keys}")
    missing_feats = [col for col in required_features if col not in df.columns]
    if missing_feats:
        raise ValueError(f"Sample dataset missing required model features: {missing_feats}")

    out = df.copy()
    out["prediction_time"] = pd.to_datetime(out["prediction_time"])
    if out.duplicated(["machineID", "prediction_time"]).any():
        raise ValueError("Sample dataset contains duplicate (machineID, prediction_time) keys.")
    return out.sort_values(["prediction_time", "machineID"]).reset_index(drop=True)


@st.cache_data
def load_scored_sample(
    model_path: str = str(MODEL_PATH),
    sample_path: str = str(SAMPLE_PATH),
    model_mtime: float = 0.0,
    sample_mtime: float = 0.0,
) -> tuple[pd.DataFrame, dict]:
    _ = sample_mtime
    pipeline, meta = load_model_artifact(model_path=model_path, mtime=model_mtime)
    raw_df = pd.read_parquet(sample_path)
    df = validate_sample_df(raw_df, meta["feature_cols"])
    scores, alerts = predict_with_artifact(pipeline, meta, df)
    df["risk_score"] = scores
    df["alert"] = alerts
    df["status"] = df["alert"].map({1: "Alert", 0: "Below threshold"})
    return df, meta


def load_dashboard_data() -> tuple[pd.DataFrame, dict]:
    if not MODEL_PATH.is_file():
        st.error(f"Missing model artifact: `{MODEL_PATH.name}`.")
        st.stop()
    if not SAMPLE_PATH.is_file():
        st.error(f"Missing demo sample: `{SAMPLE_PATH.name}`.")
        st.stop()
    try:
        return load_scored_sample(
            model_path=str(MODEL_PATH),
            sample_path=str(SAMPLE_PATH),
            model_mtime=MODEL_PATH.stat().st_mtime,
            sample_mtime=SAMPLE_PATH.stat().st_mtime,
        )
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        st.error(f"Failed to load model or demo sample: {exc}")
        st.stop()


@st.cache_data
def load_report_csv(path_str: str, mtime: float = 0.0) -> pd.DataFrame:
    _ = mtime
    path = Path(path_str)
    if not path.is_file():
        return pd.DataFrame()
    return pd.read_csv(path)


def get_comparison_report() -> pd.DataFrame:
    mtime = COMPARISON_PATH.stat().st_mtime if COMPARISON_PATH.is_file() else 0.0
    return load_report_csv(str(COMPARISON_PATH), mtime=mtime)


def get_holdout_report() -> pd.DataFrame:
    mtime = HOLDOUT_PATH.stat().st_mtime if HOLDOUT_PATH.is_file() else 0.0
    return load_report_csv(str(HOLDOUT_PATH), mtime=mtime)


def compute_snapshot_kpis(snapshot_df: pd.DataFrame, horizon_hours: int) -> dict:
    observed = int(snapshot_df["machineID"].nunique()) if not snapshot_df.empty else 0
    if observed == 0:
        return {
            "observed": 0,
            "above": 0,
            "below": 0,
            "alert_rate_str": "N/A",
            "highest_score_str": "N/A",
            "highest_machine": "None",
            "horizon_hours": int(horizon_hours),
        }

    above = int(snapshot_df.loc[snapshot_df["alert"] == 1, "machineID"].nunique())
    below = observed - above
    top_row = snapshot_df.sort_values(["risk_score", "machineID"], ascending=[False, True]).iloc[0]
    return {
        "observed": observed,
        "above": above,
        "below": below,
        "alert_rate_str": f"{100.0 * above / observed:.1f}%",
        "highest_score_str": f"{float(top_row['risk_score']):.3f}",
        "highest_machine": f"M-{int(top_row['machineID'])}",
        "horizon_hours": int(horizon_hours),
    }


def rank_inspection_queue(snapshot_df: pd.DataFrame, alerts_only: bool = False) -> pd.DataFrame:
    if snapshot_df.empty:
        return snapshot_df.copy()
    df = snapshot_df.copy()
    if alerts_only:
        df = df[df["alert"] == 1].copy()
    df = df.sort_values(["risk_score", "machineID"], ascending=[False, True]).reset_index(drop=True)
    df["rank"] = range(1, len(df) + 1)
    df["suggested_action"] = df["alert"].map(
        {
            1: "Review sensors & maintenance history",
            0: "Monitor in routine schedule",
        }
    )
    return df


def filter_fleet_snapshot(
    snapshot_df: pd.DataFrame,
    machine_query: str = "",
    status_filter: str = "All",
    sort_by: str = "Highest risk",
) -> pd.DataFrame:
    df = rank_inspection_queue(snapshot_df, alerts_only=False)
    if df.empty:
        return df

    query = machine_query.strip().lower().replace("m-", "")
    if query:
        df = df[df["machineID"].astype(str).str.contains(query, case=False, na=False)]

    if status_filter == "Alert":
        df = df[df["alert"] == 1]
    elif status_filter == "Below threshold":
        df = df[df["alert"] == 0]

    if sort_by == "Highest risk":
        df = df.sort_values(["risk_score", "machineID"], ascending=[False, True])
    elif sort_by == "Lowest risk":
        df = df.sort_values(["risk_score", "machineID"], ascending=[True, True])
    else:
        df = df.sort_values("machineID", ascending=True)
    return df.reset_index(drop=True)


def compute_alert_trend(df: pd.DataFrame, end_ts: pd.Timestamp, window_hours: int = 24) -> pd.DataFrame:
    start_ts = end_ts - pd.Timedelta(hours=window_hours)
    window = df[(df["prediction_time"] >= start_ts) & (df["prediction_time"] <= end_ts)]
    if window.empty:
        return pd.DataFrame(columns=["prediction_time", "flagged_machines", "observed_machines"])
    trend = (
        window.groupby("prediction_time", as_index=False)
        .agg(flagged_machines=("alert", "sum"), observed_machines=("machineID", "nunique"))
        .sort_values("prediction_time")
    )
    return trend
