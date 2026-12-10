import pandas as pd
import pytest

from pm.data_loader import FEATURE_COLUMNS
from pm.prepare_training_data import (
    MODEL_FEATURE_COLUMNS,
    normalize_source_features,
    prepare_training_data,
)


def test_prepare_training_data_encodes_sql_model_and_writes_purged_manifest(tmp_path):
    timestamps = pd.date_range("2015-01-01", periods=300, freq="h")
    models = ["model1", "model2", "model3", "model4"] * 75
    source_feature_columns = [
        column for column in FEATURE_COLUMNS if column not in MODEL_FEATURE_COLUMNS
    ]
    features = pd.DataFrame(
        {
            "machineID": 1,
            "prediction_time": timestamps,
            "model": models,
            **{column: 0 for column in source_feature_columns},
        }
    )
    failures = pd.DataFrame(
        {"machineID": [1], "datetime": [timestamps[150]], "failure": ["comp1"]}
    )

    features_path = tmp_path / "source_extract.csv"
    failures_path = tmp_path / "PdM_failures.csv"
    output_features = tmp_path / "processed" / "ml_features.parquet"
    output_manifest = tmp_path / "processed" / "split_manifest.csv"
    features.to_csv(features_path, index=False)
    failures.to_csv(failures_path, index=False)

    prepared, manifest = prepare_training_data(
        features_path=features_path,
        failures_path=failures_path,
        output_features_path=output_features,
        output_manifest_path=output_manifest,
    )

    saved_features = pd.read_parquet(output_features)
    saved_manifest = pd.read_csv(output_manifest, parse_dates=["prediction_time"])
    assert len(prepared) == len(saved_features) == 300
    assert "model" not in saved_features.columns
    assert all(column in saved_features.columns for column in MODEL_FEATURE_COLUMNS)
    assert saved_features.loc[0, list(MODEL_FEATURE_COLUMNS)].tolist() == [0, 0, 0]
    assert saved_features.loc[1, list(MODEL_FEATURE_COLUMNS)].tolist() == [1, 0, 0]
    assert saved_features.loc[2, list(MODEL_FEATURE_COLUMNS)].tolist() == [0, 1, 0]
    assert saved_features.loc[3, list(MODEL_FEATURE_COLUMNS)].tolist() == [0, 0, 1]
    assert set(saved_manifest["split"]) == {"train", "val", "test"}
    assert saved_manifest["machineID"].tolist() == manifest["machineID"].tolist()
    assert (
        saved_manifest["prediction_time"].astype("datetime64[ns]").tolist()
        == manifest["prediction_time"].astype("datetime64[ns]").tolist()
    )
    assert saved_manifest["split"].tolist() == manifest["split"].tolist()

    train_end = saved_manifest.loc[
        saved_manifest["split"] == "train", "prediction_time"
    ].max()
    val_start = saved_manifest.loc[
        saved_manifest["split"] == "val", "prediction_time"
    ].min()
    val_end = saved_manifest.loc[
        saved_manifest["split"] == "val", "prediction_time"
    ].max()
    test_start = saved_manifest.loc[
        saved_manifest["split"] == "test", "prediction_time"
    ].min()
    assert val_start - train_end > pd.Timedelta(hours=24)
    assert test_start - val_end > pd.Timedelta(hours=24)


def test_normalize_source_features_rejects_unknown_machine_model():
    features = pd.DataFrame(
        {
            "machineID": [1],
            "prediction_time": [pd.Timestamp("2015-01-01")],
            "model": ["unknown"],
            **{column: [0] for column in FEATURE_COLUMNS if column not in MODEL_FEATURE_COLUMNS},
        }
    )

    with pytest.raises(ValueError, match="model1, model2, model3, or model4"):
        normalize_source_features(features)
