"""Shared dataset loading and chronological split assembly for modeling."""

from pathlib import Path

import pandas as pd

from pm.labeling import create_24h_failure_labels

KEY_COLUMNS = ("machineID", "prediction_time")


def load_modeling_splits(
    features_path: str | Path = "data/processed/ml_features.parquet",
    manifest_path: str | Path = "data/processed/split_manifest.csv",
    failures_path: str | Path = "data/raw/PdM_failures.csv",
    horizon_hours: int = 24,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str], pd.DataFrame]:
    """Load point-in-time features, generate 24h labels, and apply split manifest.

    Rows without a complete forward horizon (``target`` is NaN) are excluded
    so training and evaluation only use eligible machine-hours.
    """
    features_df = pd.read_parquet(features_path)
    manifest_df = pd.read_csv(manifest_path)
    failures_df = pd.read_csv(failures_path)

    labeled_df = create_24h_failure_labels(
        features_df,
        failures_df,
        horizon_hours=horizon_hours,
    )
    labeled_df["prediction_time"] = pd.to_datetime(labeled_df["prediction_time"])
    manifest_df["prediction_time"] = pd.to_datetime(manifest_df["prediction_time"])

    merged = labeled_df.merge(
        manifest_df[["machineID", "prediction_time", "split"]],
        on=list(KEY_COLUMNS),
        how="inner",
        validate="one_to_one",
    )
    eligible = merged.dropna(subset=["target"]).copy()
    eligible["target"] = eligible["target"].astype(int)

    # Convert boolean one-hot columns to int8 for uniform numeric pipeline handling
    bool_cols = eligible.select_dtypes(include=["bool"]).columns.tolist()
    for col in bool_cols:
        eligible[col] = eligible[col].astype("int8")

    excluded = set(KEY_COLUMNS) | {"target", "split"}
    feature_cols = [col for col in eligible.columns if col not in excluded]

    train_df = eligible.loc[eligible["split"] == "train"].reset_index(drop=True)
    val_df = eligible.loc[eligible["split"] == "val"].reset_index(drop=True)
    test_df = eligible.loc[eligible["split"] == "test"].reset_index(drop=True)

    if train_df.empty or val_df.empty or test_df.empty:
        raise ValueError("Train, validation, and test splits must all be non-empty")

    return train_df, val_df, test_df, feature_cols, failures_df
