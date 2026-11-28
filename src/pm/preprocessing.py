"""Leakage-aware preprocessing and draft chronological split helpers."""

from collections.abc import Sequence
from math import floor

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_svm_preprocessor(
    numeric_features: Sequence[str],
    categorical_features: Sequence[str] = (),
) -> ColumnTransformer:
    """Build imputers/encoders/scalers to be fitted on training data only."""
    numeric_features = list(numeric_features)
    categorical_features = list(categorical_features)
    if set(numeric_features).intersection(categorical_features):
        raise ValueError("Numeric and categorical feature lists must not overlap")
    if not numeric_features and not categorical_features:
        raise ValueError("At least one numeric or categorical feature is required")

    transformers = []
    if numeric_features:
        numeric_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
                ("scaler", StandardScaler()),
            ]
        )
        transformers.append(("numeric", numeric_pipeline, numeric_features))

    if categorical_features:
        categorical_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]
        )
        transformers.append(("categorical", categorical_pipeline, categorical_features))

    return ColumnTransformer(transformers=transformers, remainder="drop")


def create_temporal_split_manifest(
    df: pd.DataFrame,
    time_col: str = "prediction_time",
    machine_col: str = "machineID",
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
    gap_hours: int = 24,
) -> pd.DataFrame:
    """Create a draft global chronological manifest with a purged time gap.

    With hourly observations and an inclusive forecast horizon, rows exactly
    ``gap_hours`` after a split cutoff are purged as well; the next included
    timestamp is strictly beyond the label horizon.
    """
    required = {machine_col, time_col}
    if not required.issubset(df.columns):
        raise ValueError(f"Data must include {sorted(required)}")
    if not 0 < train_fraction < 1:
        raise ValueError("train_fraction must be between 0 and 1")
    if not 0 < validation_fraction < 1 or train_fraction + validation_fraction >= 1:
        raise ValueError("train and validation fractions must leave rows for all three splits")
    if not isinstance(gap_hours, int) or isinstance(gap_hours, bool) or gap_hours < 0:
        raise ValueError("gap_hours must be a non-negative integer")

    keys = [machine_col, time_col]
    data = df[keys].copy()
    data[time_col] = pd.to_datetime(data[time_col])
    if data[keys].isna().any().any():
        raise ValueError("Machine identifiers and timestamps must not be missing")
    if data.duplicated(keys).any():
        raise ValueError(f"Observations must be unique by {keys}")

    timestamps = pd.Series(data[time_col].unique()).sort_values(ignore_index=True)
    if len(timestamps) < 3:
        raise ValueError("At least three unique timestamps are required")

    train_cutoff = timestamps.iloc[floor((len(timestamps) - 1) * train_fraction)]
    validation_cutoff = timestamps.iloc[
        floor((len(timestamps) - 1) * (train_fraction + validation_fraction))
    ]
    validation_start = train_cutoff + pd.Timedelta(hours=gap_hours)
    test_start = validation_cutoff + pd.Timedelta(hours=gap_hours)

    split = pd.Series("purge_or_gap", index=data.index, dtype="object")
    split.loc[data[time_col] <= train_cutoff] = "train"
    split.loc[
        (data[time_col] > validation_start) & (data[time_col] <= validation_cutoff)
    ] = "val"
    split.loc[data[time_col] > test_start] = "test"

    manifest = data.assign(split=split)
    return manifest.loc[manifest["split"].isin(["train", "val", "test"])].reset_index(drop=True)


def fit_transform_splits(
    df: pd.DataFrame,
    manifest: pd.DataFrame,
    feature_cols: Sequence[str],
    numeric_cols: Sequence[str],
    categorical_cols: Sequence[str] = (),
):
    """Fit preprocessing on train only, then transform validation and test."""
    keys = ["machineID", "prediction_time"]
    required_data = set(keys).union(feature_cols)
    required_manifest = set(keys).union({"split"})
    if not required_data.issubset(df.columns):
        raise ValueError(f"Data must include {sorted(required_data)}")
    if not required_manifest.issubset(manifest.columns):
        raise ValueError(f"Manifest must include {sorted(required_manifest)}")
    if {"target", *keys}.intersection(feature_cols):
        raise ValueError("Target and key columns must not be included as features")
    if set(numeric_cols).union(categorical_cols) != set(feature_cols):
        raise ValueError("Every feature must be declared numeric or categorical")
    if set(numeric_cols).intersection(categorical_cols):
        raise ValueError("Numeric and categorical feature lists must not overlap")

    data = df.copy()
    split_manifest = manifest.copy()
    data["prediction_time"] = pd.to_datetime(data["prediction_time"])
    split_manifest["prediction_time"] = pd.to_datetime(split_manifest["prediction_time"])
    if data.duplicated(keys).any() or split_manifest.duplicated(keys).any():
        raise ValueError("Data and manifest keys must be unique")

    merged = data.merge(
        split_manifest,
        on=keys,
        how="inner",
        validate="one_to_one",
    )
    if len(merged) != len(split_manifest):
        raise ValueError("Every manifest key must match exactly one feature row")
    if not set(merged["split"].unique()).issubset({"train", "val", "test"}):
        raise ValueError("Manifest split values must be train, val, or test")

    train_df = merged.loc[merged["split"] == "train"]
    val_df = merged.loc[merged["split"] == "val"]
    test_df = merged.loc[merged["split"] == "test"]
    if train_df.empty or val_df.empty or test_df.empty:
        raise ValueError("Train, validation, and test splits must all contain rows")

    preprocessor = build_svm_preprocessor(numeric_cols, categorical_cols)
    X_train = preprocessor.fit_transform(train_df[list(feature_cols)])
    X_val = preprocessor.transform(val_df[list(feature_cols)])
    X_test = preprocessor.transform(test_df[list(feature_cols)])

    return preprocessor, X_train, X_val, X_test, train_df, val_df, test_df
