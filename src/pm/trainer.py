import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from pm.evaluation import (
    compute_row_metrics,
    extract_continuous_scores,
    select_threshold_on_val,
)


def run_trial(
    experiment_id: str,
    model_family: str,
    params: dict,
    pipeline,
    X_train,
    y_train,
    X_val,
    y_val,
    seed: int,
):
    t0 = time.perf_counter()
    pipeline.fit(X_train, y_train)
    fit_seconds = time.perf_counter() - t0

    t1 = time.perf_counter()
    val_scores = extract_continuous_scores(pipeline, X_val)
    pred_seconds = time.perf_counter() - t1

    threshold, _ = select_threshold_on_val(y_val, val_scores, metric="f1")
    metrics = compute_row_metrics(y_val, val_scores, threshold)

    record = {
        "experiment_id": experiment_id,
        "model_family": model_family,
        "params": json.dumps(params, sort_keys=True),
        "train_rows": len(X_train),
        "seed": seed,
        "fit_seconds": round(fit_seconds, 3),
        "val_predict_seconds": round(pred_seconds, 3),
        **metrics,
    }
    return record, pipeline, val_scores


def save_artifact(
    pipeline,
    model_path: str | Path,
    feature_cols: list[str],
    threshold: float,
    model_version: str,
    seed: int = 42,
    horizon_hours: int = 24,
    val_metrics: dict | None = None,
) -> Path:
    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, model_path)

    score_type = "predict_proba" if hasattr(pipeline, "predict_proba") else "decision_function"
    metadata = {
        "model_version": model_version,
        "score_type": score_type,
        "threshold": float(threshold),
        "horizon_hours": int(horizon_hours),
        "seed": int(seed),
        "feature_cols": list(feature_cols),
        "val_metrics": val_metrics or {},
    }
    meta_path = model_path.with_name(f"{model_path.stem}_metadata.json")
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return meta_path


def load_artifact(model_path: str | Path) -> tuple[object, dict]:
    model_path = Path(model_path)
    meta_path = model_path.with_name(f"{model_path.stem}_metadata.json")
    pipeline = joblib.load(model_path)
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    return pipeline, metadata


def predict_with_artifact(pipeline, metadata: dict, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    feature_cols = metadata["feature_cols"]
    missing = [col for col in feature_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Input data missing required model features: {missing}")

    X = df[feature_cols].copy()
    for col in X.select_dtypes(include=["bool"]).columns:
        X[col] = X[col].astype("int8")

    scores = extract_continuous_scores(pipeline, X)
    alerts = (scores >= float(metadata["threshold"])).astype(int)
    return scores, alerts
