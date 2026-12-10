import pandas as pd

from pm.data_loader import FEATURE_COLUMNS
from pm.prepare_training_data import prepare_training_data


def test_prepare_training_data_writes_features_and_purged_manifest(tmp_path):
    timestamps = pd.date_range("2015-01-01", periods=300, freq="h")
    features = pd.DataFrame(
        {
            "machineID": 1,
            "prediction_time": timestamps,
            **{column: 0 for column in FEATURE_COLUMNS},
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
    assert list(saved_features.columns) == list(features.columns)
    assert saved_manifest["machineID"].tolist() == manifest["machineID"].tolist()
    assert saved_manifest["prediction_time"].astype("datetime64[ns]").tolist() == manifest["prediction_time"].astype("datetime64[ns]").tolist()
    assert saved_manifest["split"].tolist() == manifest["split"].tolist()
    assert set(saved_manifest["split"]) == {"train", "val", "test"}

    train_end = saved_manifest.loc[saved_manifest["split"] == "train", "prediction_time"].max()
    val_start = saved_manifest.loc[saved_manifest["split"] == "val", "prediction_time"].min()
    val_end = saved_manifest.loc[saved_manifest["split"] == "val", "prediction_time"].max()
    test_start = saved_manifest.loc[saved_manifest["split"] == "test", "prediction_time"].min()
    assert val_start - train_end > pd.Timedelta(hours=24)
    assert test_start - val_end > pd.Timedelta(hours=24)
