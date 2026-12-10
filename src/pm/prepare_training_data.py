"""Prepare modeling features and a reproducible chronological split manifest."""

from pathlib import Path

import pandas as pd

from pm.data_loader import FEATURE_COLUMNS, validate_feature_schema
from pm.labeling import create_24h_failure_labels
from pm.preprocessing import create_temporal_split_manifest

FEATURES_SOURCE = Path("data/interim/source_extract.csv")
FAILURES_SOURCE = Path("data/raw/PdM_failures.csv")
FEATURES_OUTPUT = Path("data/processed/ml_features.parquet")
MANIFEST_OUTPUT = Path("data/processed/split_manifest.csv")
MODEL_FEATURE_COLUMNS = ("model_model2", "model_model3", "model_model4")
MODEL_CATEGORIES = ("model1", "model2", "model3", "model4")


def normalize_source_features(features: pd.DataFrame) -> pd.DataFrame:
    """Convert the SQL extract's categorical model field to the training schema."""
    features = features.copy()
    existing_model_features = set(MODEL_FEATURE_COLUMNS).intersection(features.columns)

    if "model" in features.columns:
        if existing_model_features:
            raise ValueError(
                "Source data must contain either the categorical 'model' column or "
                "all encoded model columns, not both"
            )

        model = features["model"].astype("string").str.strip().str.lower()
        unknown = sorted(set(model.dropna().unique()) - set(MODEL_CATEGORIES))
        if model.isna().any() or unknown:
            raise ValueError(
                "The SQL 'model' column must contain only model1, model2, model3, or model4; "
                f"unknown values: {unknown}"
            )

        for category, feature_column in zip(MODEL_CATEGORIES[1:], MODEL_FEATURE_COLUMNS):
            features[feature_column] = (model == category).astype("int8")
        features = features.drop(columns=["model"])
    elif existing_model_features and existing_model_features != set(MODEL_FEATURE_COLUMNS):
        raise ValueError(
            "Encoded source data must include all model columns: "
            f"{list(MODEL_FEATURE_COLUMNS)}"
        )

    validate_feature_schema(features)
    return features


def prepare_training_data(
    features_path: str | Path = FEATURES_SOURCE,
    failures_path: str | Path = FAILURES_SOURCE,
    output_features_path: str | Path = FEATURES_OUTPUT,
    output_manifest_path: str | Path = MANIFEST_OUTPUT,
    horizon_hours: int = 24,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Write loader-ready features and a target-aware purged split manifest."""
    features = pd.read_csv(features_path, parse_dates=["prediction_time"])
    failures = pd.read_csv(failures_path, parse_dates=["datetime"])

    features = normalize_source_features(features)
    labeled = create_24h_failure_labels(features, failures, horizon_hours=horizon_hours)
    eligible_keys = labeled.dropna(subset=["target"])[["machineID", "prediction_time"]]
    manifest = create_temporal_split_manifest(eligible_keys, gap_hours=horizon_hours)

    feature_output = Path(output_features_path)
    manifest_output = Path(output_manifest_path)
    feature_output.parent.mkdir(parents=True, exist_ok=True)
    manifest_output.parent.mkdir(parents=True, exist_ok=True)

    features.to_parquet(feature_output, index=False)
    manifest.to_csv(manifest_output, index=False)
    return features, manifest


if __name__ == "__main__":
    features, manifest = prepare_training_data()
    split_counts = manifest["split"].value_counts().sort_index().to_dict()
    print(f"Saved {len(features):,} feature rows to {FEATURES_OUTPUT}")
    print(f"Saved {len(manifest):,} split rows to {MANIFEST_OUTPUT}")
    print(f"Manifest split counts: {split_counts}")
