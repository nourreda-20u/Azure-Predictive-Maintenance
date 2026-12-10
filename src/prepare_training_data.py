"""Prepare modeling features and a reproducible chronological split manifest."""

from pathlib import Path

import pandas as pd

from pm.data_loader import validate_feature_schema
from pm.labeling import create_24h_failure_labels
from pm.preprocessing import create_temporal_split_manifest

FEATURES_SOURCE = Path("data/interim/source_extract.csv")
FAILURES_SOURCE = Path("data/raw/PdM_failures.csv")
FEATURES_OUTPUT = Path("data/processed/ml_features.parquet")
MANIFEST_OUTPUT = Path("data/processed/split_manifest.csv")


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

    validate_feature_schema(features)
    labeled = create_24h_failure_labels(features, failures, horizon_hours=horizon_hours)
    eligible_keys = labeled.dropna(subset=["target"])[["machineID", "prediction_time"]]
    manifest = create_temporal_split_manifest(
        eligible_keys,
        gap_hours=horizon_hours,
    )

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
