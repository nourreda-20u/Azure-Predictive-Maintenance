import time
from pathlib import Path

import pandas as pd
import yaml
from sklearn.kernel_approximation import Nystroem
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC, LinearSVC

from pm.data_loader import load_modeling_splits
from pm.evaluation import extract_continuous_scores
from pm.preprocessing import build_svm_preprocessor
from pm.trainer import run_trial, save_artifact


def build_svm_pipeline(feature_cols: list[str], estimator, kernel_approx=None) -> Pipeline:
    steps = [("preprocessor", build_svm_preprocessor(numeric_features=feature_cols))]
    if kernel_approx is not None:
        steps.append(("kernel_approx", kernel_approx))
    steps.append(("model", estimator))
    return Pipeline(steps=steps)


def load_config(path: str | Path = "configs/svm_search.yaml") -> dict:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    for key in ("seed", "prediction_horizon_hours", "linear_svm", "rbf_nystroem_svm", "exact_rbf_svc_sample"):
        if key not in cfg:
            raise ValueError(f"Missing required key in {path}: {key}")
    return cfg


def run_runtime_benchmark(X_train, y_train, feature_cols, sizes, seed):
    rows = []
    for n in sizes:
        X_sub, y_sub = X_train.iloc[:n], y_train[:n]
        variants = [
            ("linear_svc", build_svm_pipeline(feature_cols, LinearSVC(C=1.0, class_weight="balanced", dual=False, max_iter=3000, random_state=seed))),
            ("nystroem_rbf", build_svm_pipeline(feature_cols, LinearSVC(C=1.0, class_weight="balanced", dual=False, max_iter=3000, random_state=seed), Nystroem(kernel="rbf", n_components=200, random_state=seed))),
            ("exact_rbf_svc", build_svm_pipeline(feature_cols, SVC(C=1.0, kernel="rbf", class_weight="balanced", random_state=seed))),
        ]
        for label, pipe in variants:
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
    cfg = load_config()
    seed = int(cfg["seed"])
    horizon = int(cfg["prediction_horizon_hours"])

    train_df, val_df, _, feature_cols, _ = load_modeling_splits(horizon_hours=horizon)
    X_train, y_train = train_df[feature_cols], train_df["target"].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df["target"].to_numpy()

    Path("reports").mkdir(parents=True, exist_ok=True)
    bench_df = run_runtime_benchmark(X_train, y_train, feature_cols, cfg.get("runtime_benchmark_sizes", [5000, 15000, 30000]), seed)
    bench_df.to_csv("reports/svm_runtime_benchmark.csv", index=False)

    records = []
    best = {"score": -1.0}

    for trial in cfg["linear_svm"]["trials"]:
        exp_id = trial["id"]
        params = {k: v for k, v in trial.items() if k != "id"}
        pipe = build_svm_pipeline(feature_cols, LinearSVC(random_state=seed, **params))
        rec, fitted, val_scores = run_trial(exp_id, "linear_svm", params, pipe, X_train, y_train, X_val, y_val, seed)
        records.append(rec)
        print(f"[{exp_id}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({rec['fit_seconds']}s)", flush=True)
        if rec["pr_auc"] > best["score"]:
            best = {"score": rec["pr_auc"], "pipe": fitted, "scores": val_scores, "rec": rec}

    for trial in cfg["rbf_nystroem_svm"]["trials"]:
        exp_id = trial["id"]
        n_comp = int(trial["n_components"])
        gamma_raw = trial["gamma"]
        gamma_val = (1.0 / len(feature_cols)) if gamma_raw == "scale" else float(gamma_raw)
        svc_params = {k: v for k, v in trial.items() if k not in {"id", "n_components", "gamma"}}
        pipe = build_svm_pipeline(
            feature_cols,
            LinearSVC(random_state=seed, **svc_params),
            Nystroem(kernel="rbf", gamma=gamma_val, n_components=n_comp, random_state=seed),
        )
        rec, fitted, val_scores = run_trial(exp_id, "rbf_nystroem_svm", trial, pipe, X_train, y_train, X_val, y_val, seed)
        records.append(rec)
        print(f"[{exp_id}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({rec['fit_seconds']}s)", flush=True)
        if rec["pr_auc"] > best["score"]:
            best = {"score": rec["pr_auc"], "pipe": fitted, "scores": val_scores, "rec": rec}

    for trial in cfg["exact_rbf_svc_sample"]["trials"]:
        exp_id = trial["id"]
        max_rows = int(trial["max_train_rows"])
        svc_params = {k: v for k, v in trial.items() if k not in {"id", "max_train_rows"}}
        pipe = build_svm_pipeline(feature_cols, SVC(kernel="rbf", random_state=seed, **svc_params))
        rec, fitted, val_scores = run_trial(
            exp_id,
            "exact_rbf_svc_sample",
            trial,
            pipe,
            X_train.iloc[-max_rows:],
            y_train[-max_rows:],
            X_val,
            y_val,
            seed,
        )
        records.append(rec)
        print(f"[{exp_id}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({rec['fit_seconds']}s)", flush=True)
        if rec["pr_auc"] > best["score"]:
            best = {"score": rec["pr_auc"], "pipe": fitted, "scores": val_scores, "rec": rec}

    Path("data/predictions").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv("reports/svm_experiments.csv", index=False)

    save_artifact(
        best["pipe"],
        "models/best_svm.joblib",
        feature_cols=feature_cols,
        threshold=best["rec"]["threshold"],
        model_version=best["rec"]["experiment_id"],
        seed=seed,
        horizon_hours=horizon,
        val_metrics={k: best["rec"][k] for k in ("pr_auc", "roc_auc", "f1", "precision", "recall")},
    )

    val_pred_df = val_df[["machineID", "prediction_time", "target"]].copy()
    val_pred_df["svm_score"] = best["scores"]
    val_pred_df.to_csv("data/predictions/svm_validation_scores.csv", index=False)
    print(f"Saved {best['rec']['experiment_id']} with Val PR-AUC={best['score']:.4f} and metadata.")


if __name__ == "__main__":
    main()
