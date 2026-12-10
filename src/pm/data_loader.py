from pathlib import Path

import pandas as pd

from pm.labeling import create_24h_failure_labels

KEY_COLUMNS = ("machineID", "prediction_time")

FEATURE_COLUMNS = (
    "age",
    "volt",
    "rotate",
    "pressure",
    "vibration",
    "n_obs_24h",
    "has_full_window",
    "volt_mean_24h",
    "volt_std_24h",
    "volt_min_24h",
    "volt_max_24h",
    "volt_lag1h",
    "rotate_mean_24h",
    "rotate_std_24h",
    "rotate_min_24h",
    "rotate_max_24h",
    "rotate_lag1h",
    "pressure_mean_24h",
    "pressure_std_24h",
    "pressure_min_24h",
    "pressure_max_24h",
    "pressure_lag1h",
    "vibration_mean_24h",
    "vibration_std_24h",
    "vibration_min_24h",
    "vibration_max_24h",
    "vibration_lag1h",
    "error1_count_24h",
    "error2_count_24h",
    "error3_count_24h",
    "error4_count_24h",
    "error5_count_24h",
    "hours_since_maint_comp1",
    "hours_since_maint_comp2",
    "hours_since_maint_comp3",
    "hours_since_maint_comp4",
    "model_model2",
    "model_model3",
    "model_model4",
)


def validate_feature_schema(df: pd.DataFrame, feature_cols: tuple[str, ...] = FEATURE_COLUMNS) -> None:
    missing = [col for col in feature_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required feature columns: {missing}")

    forbidden = {"target", "split", "failure"} | set(KEY_COLUMNS)
    leaked = forbidden.intersection(feature_cols)
    if leaked:
        raise ValueError(f"Forbidden columns in feature list: {sorted(leaked)}")


def validate_chronological_splits(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
    min_gap_hours: int = 24,
) -> None:
    if train_df.empty or val_df.empty or test_df.empty:
        raise ValueError("Train, validation, and test splits must all be non-empty")

    gap = pd.Timedelta(hours=min_gap_hours)
    if val_df["prediction_time"].min() - train_df["prediction_time"].max() <= gap:
        raise ValueError(f"Validation split must start strictly more than {min_gap_hours}h after train")
    if test_df["prediction_time"].min() - val_df["prediction_time"].max() <= gap:
        raise ValueError(f"Test split must start strictly more than {min_gap_hours}h after validation")


def load_modeling_splits(
    features_path: str | Path = "data/processed/ml_features.parquet",
    manifest_path: str | Path = "data/processed/split_manifest.csv",
    failures_path: str | Path = "data/raw/PdM_failures.csv",
    horizon_hours: int = 24,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str], pd.DataFrame]:
    features_df = pd.read_parquet(features_path)
    manifest_df = pd.read_csv(manifest_path)
    failures_df = pd.read_csv(failures_path)

    validate_feature_schema(features_df)

    labeled_df = create_24h_failure_labels(features_df, failures_df, horizon_hours=horizon_hours)
    labeled_df["prediction_time"] = pd.to_datetime(labeled_df["prediction_time"])
    manifest_df["prediction_time"] = pd.to_datetime(manifest_df["prediction_time"])

    valid_splits = {"train", "val", "test"}
    unknown = set(manifest_df["split"].unique()) - valid_splits
    if unknown:
        raise ValueError(f"Unexpected split labels in manifest: {sorted(unknown)}")

    merged = labeled_df.merge(
        manifest_df[["machineID", "prediction_time", "split"]],
        on=list(KEY_COLUMNS),
        how="inner",
        validate="one_to_one",
    )
    if len(merged) != len(manifest_df):
        raise ValueError(
            f"Manifest key mismatch: expected {len(manifest_df)} rows, matched {len(merged)}"
        )

    eligible = merged.dropna(subset=["target"]).copy()
    eligible["target"] = eligible["target"].astype(int)

    for col in eligible.select_dtypes(include=["bool"]).columns:
        eligible[col] = eligible[col].astype("int8")

    feature_cols = list(FEATURE_COLUMNS)
    sort_cols = ["prediction_time", "machineID"]
    train_df = eligible.loc[eligible["split"] == "train"].sort_values(sort_cols).reset_index(drop=True)
    val_df = eligible.loc[eligible["split"] == "val"].sort_values(sort_cols).reset_index(drop=True)
    test_df = eligible.loc[eligible["split"] == "test"].sort_values(sort_cols).reset_index(drop=True)

    validate_chronological_splits(train_df, val_df, test_df, min_gap_hours=horizon_hours)
    return train_df, val_df, test_df, feature_cols, failures_df
