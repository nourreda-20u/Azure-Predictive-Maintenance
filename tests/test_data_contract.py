import numpy as np
import pandas as pd
import pytest

from pm.labeling import create_24h_failure_labels
from pm.preprocessing import (
    create_temporal_split_manifest,
    fit_transform_splits,
)


def test_failure_label_uses_strict_lower_and_inclusive_upper_bounds():
    times = pd.date_range("2015-01-01", periods=49, freq="h")
    observations = pd.concat(
        [
            pd.DataFrame({"machineID": machine, "prediction_time": times})
            for machine in (1, 2)
        ],
        ignore_index=True,
    )
    failures = pd.DataFrame(
        {
            "machineID": [1, 1, 1, 2],
            "datetime": [times[24], times[24], times[48], times[24]],
            "failure": ["comp1", "comp2", "comp1", "comp1"],
        }
    )

    labeled = create_24h_failure_labels(observations, failures)
    machine_one = labeled.loc[labeled["machineID"] == 1].reset_index(drop=True)
    machine_two = labeled.loc[labeled["machineID"] == 2].reset_index(drop=True)

    assert machine_one.loc[0, "target"] == 1
    assert machine_one.loc[23, "target"] == 1
    assert machine_one.loc[24, "target"] == 1
    assert machine_one.loc[25, "target"] != machine_one.loc[25, "target"]
    assert machine_two.loc[24, "target"] == 0


def test_failure_labels_are_machine_specific_and_tail_is_unlabeled():
    times = pd.date_range("2015-01-01", periods=49, freq="h")
    observations = pd.concat(
        [
            pd.DataFrame({"machineID": machine, "prediction_time": times})
            for machine in (1, 2)
        ],
        ignore_index=True,
    )
    failures = pd.DataFrame({"machineID": [1], "datetime": [times[24]]})

    labeled = create_24h_failure_labels(observations, failures)
    machine_two = labeled.loc[labeled["machineID"] == 2].reset_index(drop=True)

    assert machine_two.loc[0, "target"] == 0
    assert machine_two.loc[24, "target"] == 0
    assert machine_two.loc[25, "target"] != machine_two.loc[25, "target"]


def test_temporal_manifest_purges_full_inclusive_horizon():
    times = pd.date_range("2015-01-01", periods=200, freq="h")
    observations = pd.DataFrame(
        [
            {"machineID": machine, "prediction_time": timestamp}
            for timestamp in times
            for machine in (1, 2)
        ]
    )

    manifest = create_temporal_split_manifest(observations, gap_hours=24)
    bounds = manifest.groupby("split")["prediction_time"].agg(["min", "max"])

    assert bounds.loc["train", "max"] + pd.Timedelta(hours=24) < bounds.loc["val", "min"]
    assert bounds.loc["val", "max"] + pd.Timedelta(hours=24) < bounds.loc["test", "min"]
    assert not manifest.duplicated(["machineID", "prediction_time"]).any()


def test_preprocessor_fits_numeric_steps_on_train_only_and_handles_categories():
    times = pd.date_range("2015-01-01", periods=4, freq="h")
    data = pd.DataFrame(
        {
            "machineID": [1, 1, 1, 1],
            "prediction_time": times,
            "sensor": [1.0, 3.0, 1000.0, 3000.0],
            "model": ["a", "b", "unseen", "unseen"],
            "target": [0, 1, 0, 1],
        }
    )
    manifest = pd.DataFrame(
        {
            "machineID": [1, 1, 1, 1],
            "prediction_time": times,
            "split": ["train", "train", "val", "test"],
        }
    )

    prep, X_train, X_val, X_test, *_ = fit_transform_splits(
        data,
        manifest,
        feature_cols=["sensor", "model"],
        numeric_cols=["sensor"],
        categorical_cols=["model"],
    )

    scaler = prep.named_transformers_["numeric"].named_steps["scaler"]
    assert scaler.mean_[0] == 2.0
    assert X_train.shape[0] == 2
    assert X_val.shape[0] == X_test.shape[0] == 1
    assert np.isfinite(X_val).all()


def test_preprocessing_rejects_target_as_a_feature():
    data = pd.DataFrame(
        {
            "machineID": [1, 1, 1],
            "prediction_time": pd.date_range("2015-01-01", periods=3, freq="h"),
            "target": [0, 1, 0],
        }
    )
    manifest = data[["machineID", "prediction_time"]].assign(
        split=["train", "val", "test"]
    )

    with pytest.raises(ValueError, match="Target and key"):
        fit_transform_splits(
            data,
            manifest,
            feature_cols=["target"],
            numeric_cols=["target"],
        )
