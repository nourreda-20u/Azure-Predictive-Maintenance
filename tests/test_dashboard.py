import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("streamlit")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.config import MODEL_PATH, SAMPLE_PATH
from dashboard.data_service import (
    compute_alert_trend,
    compute_snapshot_kpis,
    filter_fleet_snapshot,
    load_scored_sample,
    rank_inspection_queue,
    validate_sample_df,
)
from pm.trainer import load_artifact, predict_with_artifact


def test_compute_snapshot_kpis_handles_empty_and_populated():
    empty_kpis = compute_snapshot_kpis(pd.DataFrame(columns=["machineID", "risk_score", "alert"]), horizon_hours=24)
    assert empty_kpis["observed"] == 0
    assert empty_kpis["alert_rate_str"] == "N/A"
    assert empty_kpis["highest_score_str"] == "N/A"

    snap = pd.DataFrame(
        {
            "machineID": [10, 20, 30, 40],
            "risk_score": [0.91, 0.75, 0.40, 0.12],
            "alert": [1, 1, 0, 0],
        }
    )
    kpis = compute_snapshot_kpis(snap, horizon_hours=24)
    assert kpis["observed"] == 4
    assert kpis["above"] == 2
    assert kpis["below"] == 2
    assert kpis["alert_rate_str"] == "50.0%"
    assert kpis["highest_score_str"] == "0.910"
    assert kpis["highest_machine"] == "M-10"


def test_filter_and_rank_fleet_snapshot():
    snap = pd.DataFrame(
        {
            "machineID": [18, 42, 7],
            "prediction_time": pd.Timestamp("2015-12-15 23:00"),
            "risk_score": [0.91, 0.79, 0.30],
            "alert": [1, 1, 0],
            "status": ["Alert", "Alert", "Below threshold"],
        }
    )

    queue = rank_inspection_queue(snap, alerts_only=True)
    assert queue["machineID"].tolist() == [18, 42]
    assert queue["rank"].tolist() == [1, 2]

    filtered = filter_fleet_snapshot(snap, machine_query="M-42", status_filter="Alert", sort_by="Highest risk")
    assert filtered["machineID"].tolist() == [42]

    asc = filter_fleet_snapshot(snap, sort_by="Machine ID")
    assert asc["machineID"].tolist() == [7, 18, 42]


def test_compute_alert_trend_bounds_window():
    times = pd.date_range("2015-12-01 00:00", periods=48, freq="h")
    df = pd.DataFrame({"machineID": 1, "prediction_time": times, "alert": [1 if i >= 40 else 0 for i in range(48)]})
    trend = compute_alert_trend(df, end_ts=times[-1], window_hours=24)
    assert len(trend) == 25
    assert int(trend["flagged_machines"].sum()) == 8


def test_validate_sample_df_rejects_bad_inputs():
    with pytest.raises(ValueError, match="empty"):
        validate_sample_df(pd.DataFrame(), ["volt"])

    dup = pd.DataFrame(
        {
            "machineID": [1, 1],
            "prediction_time": ["2015-12-01 00:00", "2015-12-01 00:00"],
            "volt": [170.0, 171.0],
        }
    )
    with pytest.raises(ValueError, match="duplicate"):
        validate_sample_df(dup, ["volt"])


def test_dashboard_scoring_matches_direct_artifact_inference():
    scored_df, _meta = load_scored_sample(
        model_path=str(MODEL_PATH),
        sample_path=str(SAMPLE_PATH),
        model_mtime=MODEL_PATH.stat().st_mtime,
        sample_mtime=SAMPLE_PATH.stat().st_mtime,
    )
    pipe, direct_meta = load_artifact(MODEL_PATH)
    sample_slice = scored_df.head(50)
    direct_scores, direct_alerts = predict_with_artifact(pipe, direct_meta, sample_slice)

    assert np.allclose(sample_slice["risk_score"].to_numpy(), direct_scores)
    assert np.array_equal(sample_slice["alert"].to_numpy(), direct_alerts)


def test_donut_chart_hides_zero_slice_text_and_places_legend_below():
    from dashboard.charts import plot_fleet_status_donut

    fig = plot_fleet_status_donut(above=0, below=10)
    pie_trace = fig.data[0]
    assert list(pie_trace.text) == ["100%", ""]
    assert fig.layout.legend.y < 0
