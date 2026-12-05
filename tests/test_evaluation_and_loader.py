"""Unit tests for shared evaluation helpers."""

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier

from pm.evaluation import (
    compute_event_metrics,
    compute_row_metrics,
    extract_continuous_scores,
    select_threshold_on_val,
)


def test_select_threshold_and_row_metrics():
    y_val = np.array([0, 0, 0, 1, 1, 1])
    scores = np.array([0.1, 0.2, 0.3, 0.7, 0.8, 0.9])
    thr, best_f1 = select_threshold_on_val(y_val, scores, metric="f1")
    assert 0.3 < thr <= 0.7
    assert best_f1 == 1.0

    metrics = compute_row_metrics(y_val, scores, thr)
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0
    assert metrics["roc_auc"] == 1.0
    assert metrics["pr_auc"] == 1.0


def test_compute_event_metrics_groups_simultaneous_failures():
    times = pd.date_range("2015-01-01 00:00:00", periods=30, freq="h")
    keys_df = pd.DataFrame({"machineID": 1, "prediction_time": times})
    scores = np.zeros(len(times), dtype=float)
    # Alert 5 hours before failure at index 20 (2015-01-01 20:00)
    scores[15] = 0.9
    # False alert at index 25 (after failure)
    scores[25] = 0.8

    # Two simultaneous component failures at index 20 -> should count as 1 independent event
    failures_df = pd.DataFrame(
        {
            "machineID": [1, 1],
            "datetime": [times[20], times[20]],
            "failure": ["comp1", "comp2"],
        }
    )

    evt = compute_event_metrics(keys_df, scores, threshold=0.5, failures_df=failures_df, horizon_hours=24)
    assert evt["total_failure_events"] == 1
    assert evt["detected_events"] == 1
    assert evt["event_recall"] == 1.0
    assert evt["mean_lead_time_hours"] == 5.0
    assert evt["false_alert_hours"] == 1


def test_extract_continuous_scores_supports_proba():
    X = np.array([[0.0], [1.0], [0.0], [1.0]])
    y = np.array([0, 1, 0, 1])
    clf = DummyClassifier(strategy="prior").fit(X, y)
    scores = extract_continuous_scores(clf, X)
    assert scores.shape == (4,)
    assert np.allclose(scores, 0.5)
