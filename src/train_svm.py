"""Reproducible SVM training with scaling inside pipelines and runtime profiling."""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.kernel_approximation import Nystroem
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC, SVC

from pm.data_loader import load_modeling_splits
from pm.evaluation import compute_row_metrics, extract_continuous_scores, select_threshold_on_val
from pm.preprocessing import build_svm_preprocessor


def build_svm_pipeline(feature_cols: list[str], estimator, kernel_approx=None) -> Pipeline:
    """Build train-only preprocessor + optional kernel approximation + SVM."""
    steps = [("preprocessor", build_svm_preprocessor(numeric_features=feature_cols))]
    if kernel_approx is not None:
        steps.append(("kernel_approx", kernel_approx))
    steps.append(("model", estimator))
    return Pipeline(steps=steps)


def run_runtime_benchmark(X_train, y_train, feature_cols, sizes, seed):
    """Profile fit/predict runtime before attempting expensive exact RBF SVC."""
    rows = []
    for n in sizes:
        X_sub = X_train.iloc[:n]
        y_sub = y_train[:n]

        for label, pipe in [
            ("linear_svc", build_svm_pipeline(feature_cols, LinearSVC(C=1.0, class_weight="balanced", dual=False, max_iter=3000, random_state=seed))),
            ("nystroem_rbf", build_svm_pipeline(feature_cols, LinearSVC(C=1.0, class_weight="balanced", dual=False, max_iter=3000, random_state=seed), Nystroem(kernel="rbf", n_components=200, random_state=seed))),
            ("exact_rbf_svc", build_svm_pipeline(feature_cols, SVC(C=1.0, kernel="rbf", class_weight="balanced", random_state=seed))),
        ]:
            t0 = time.perf_counter()
            pipe.fit(X_sub, y_sub)
            fit_s = time.perf_counter() - t0
            t1 = time.perf_counter()
            _ = extract_continuous_scores(pipe, X_sub.iloc[:2000])
            pred_s = time.perf_counter() - t1
            rows.append({"n_train_rows": n, "variant": label, "fit_seconds": round(fit_s, 3), "predict_2k_seconds": round(pred_s, 3)})
            print(f"[benchmark n={n}] {label}: fit={fit_s:.3f}s", flush=True)
    return pd.DataFrame(rows)


def main():
    cfg = yaml.safe_load(Path("configs/svm_search.yaml").read_text(encoding="utf-8"))
    seed = int(cfg.get("seed", 42))

    train_df, val_df, _, feature_cols, _ = load_modeling_splits()
    X_train, y_train = train_df[feature_cols], train_df["target"].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df["target"].to_numpy()

    # 1. Runtime feasibility benchmark
    bench_df = run_runtime_benchmark(
        X_train, y_train, feature_cols, cfg.get("runtime_benchmark_sizes", [5000, 15000, 30000]), seed
    )
    Path("reports").mkdir(parents=True, exist_ok=True)
    bench_df.to_csv("reports/svm_runtime_benchmark.csv", index=False)

    records = []
    best_score = -1.0
    best_pipe = None
    best_scores = None
    best_id = ""

    # 2. LinearSVC tuning on full training set
    for idx, c_val in enumerate(cfg["linear_svm"]["C"], start=1):
        params = {"variant": "linear_svc", "C": c_val, "class_weight": "balanced"}
        pipe = build_svm_pipeline(
            feature_cols,
            LinearSVC(C=c_val, class_weight="balanced", dual=False, max_iter=3000, random_state=seed),
        )
        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        fit_s = time.perf_counter() - t0
        t1 = time.perf_counter()
        val_scores = extract_continuous_scores(pipe, X_val)
        pred_s = time.perf_counter() - t1

        thr, _ = select_threshold_on_val(y_val, val_scores, metric="f1")
        metrics = compute_row_metrics(y_val, val_scores, thr)
        rec = {
            "experiment_id": f"svm_lin_{idx:02d}",
            "model_family": "linear_svm",
            "params": json.dumps(params, sort_keys=True),
            "train_rows": len(X_train),
            "seed": seed,
            "fit_seconds": round(fit_s, 3),
            "val_predict_seconds": round(pred_s, 3),
            **metrics,
        }
        records.append(rec)
        print(f"[{rec['experiment_id']}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({fit_s:.2f}s)", flush=True)
        if rec["pr_auc"] > best_score:
            best_score = rec["pr_auc"]
            best_pipe = pipe
            best_scores = val_scores
            best_id = rec["experiment_id"]

    # 3. Nystroem RBF approximation + LinearSVC on full training set
    rbf_trials = [
        {"n_components": 200, "gamma": "scale", "C": 1.0},
        {"n_components": 300, "gamma": 0.02, "C": 1.0},
        {"n_components": 300, "gamma": 0.05, "C": 1.0},
        {"n_components": 300, "gamma": 0.02, "C": 10.0},
    ]
    for idx, p in enumerate(rbf_trials, start=1):
        gamma_val = (1.0 / len(feature_cols)) if p["gamma"] == "scale" else float(p["gamma"])
        pipe = build_svm_pipeline(
            feature_cols,
            LinearSVC(C=p["C"], class_weight="balanced", dual=False, max_iter=3000, random_state=seed),
            Nystroem(kernel="rbf", gamma=gamma_val, n_components=p["n_components"], random_state=seed),
        )
        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        fit_s = time.perf_counter() - t0
        t1 = time.perf_counter()
        val_scores = extract_continuous_scores(pipe, X_val)
        pred_s = time.perf_counter() - t1

        thr, _ = select_threshold_on_val(y_val, val_scores, metric="f1")
        metrics = compute_row_metrics(y_val, val_scores, thr)
        rec = {
            "experiment_id": f"svm_nystroem_{idx:02d}",
            "model_family": "rbf_nystroem_svm",
            "params": json.dumps(p, sort_keys=True),
            "train_rows": len(X_train),
            "seed": seed,
            "fit_seconds": round(fit_s, 3),
            "val_predict_seconds": round(pred_s, 3),
            **metrics,
        }
        records.append(rec)
        print(f"[{rec['experiment_id']}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({fit_s:.2f}s)", flush=True)
        if rec["pr_auc"] > best_score:
            best_score = rec["pr_auc"]
            best_pipe = pipe
            best_scores = val_scores
            best_id = rec["experiment_id"]

    # 4. Exact RBF SVC on capped 25k recent training rows for reference
    max_exact = int(cfg["exact_rbf_svc_sample"]["max_train_rows"])
    X_train_cap = X_train.iloc[-max_exact:]
    y_train_cap = y_train[-max_exact:]
    exact_pipe = build_svm_pipeline(
        feature_cols,
        SVC(C=1.0, kernel="rbf", gamma="scale", class_weight="balanced", random_state=seed),
    )
    t0 = time.perf_counter()
    exact_pipe.fit(X_train_cap, y_train_cap)
    fit_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    val_scores = extract_continuous_scores(exact_pipe, X_val)
    pred_s = time.perf_counter() - t1
    thr, _ = select_threshold_on_val(y_val, val_scores, metric="f1")
    metrics = compute_row_metrics(y_val, val_scores, thr)
    rec = {
        "experiment_id": "svm_exact_rbf_25k",
        "model_family": "exact_rbf_svc_sample",
        "params": json.dumps({"C": 1.0, "gamma": "scale", "max_train_rows": max_exact}, sort_keys=True),
        "train_rows": len(X_train_cap),
        "seed": seed,
        "fit_seconds": round(fit_s, 3),
        "val_predict_seconds": round(pred_s, 3),
        **metrics,
    }
    records.append(rec)
    print(f"[{rec['experiment_id']}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({fit_s:.2f}s)")
    if rec["pr_auc"] > best_score:
        best_score = rec["pr_auc"]
        best_pipe = exact_pipe
        best_scores = val_scores
        best_id = rec["experiment_id"]

    Path("models").mkdir(parents=True, exist_ok=True)
    Path("data/predictions").mkdir(parents=True, exist_ok=True)

    pd.DataFrame(records).to_csv("reports/svm_experiments.csv", index=False)
    joblib.dump(best_pipe, "models/best_svm.joblib")

    val_pred_df = val_df[["machineID", "prediction_time", "target"]].copy()
    val_pred_df["svm_score"] = best_scores
    val_pred_df.to_csv("data/predictions/svm_validation_scores.csv", index=False)
    print(f"Saved best_svm ({best_id}) with Val PR-AUC={best_score:.4f}.")


if __name__ == "__main__":
    main()
