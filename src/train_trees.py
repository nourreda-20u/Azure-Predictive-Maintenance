"""Reproducible Decision Tree and Random Forest training on fixed chronological splits."""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from pm.data_loader import load_modeling_splits
from pm.evaluation import (
    compute_row_metrics,
    extract_continuous_scores,
    select_threshold_on_val,
)


def build_tree_pipeline(estimator) -> Pipeline:
    """Wrap a tree estimator with train-only median imputation."""
    return Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("model", estimator),
        ]
    )


def evaluate_candidate(name, family, params, pipeline, X_train, y_train, X_val, y_val, seed):
    """Fit pipeline on train, score val, and return metrics + fitted pipeline."""
    t0 = time.perf_counter()
    pipeline.fit(X_train, y_train)
    fit_time = time.perf_counter() - t0

    t1 = time.perf_counter()
    val_scores = extract_continuous_scores(pipeline, X_val)
    pred_time = time.perf_counter() - t1

    thr, _ = select_threshold_on_val(y_val, val_scores, metric="f1")
    metrics = compute_row_metrics(y_val, val_scores, thr)
    record = {
        "experiment_id": name,
        "model_family": family,
        "params": json.dumps(params, sort_keys=True),
        "seed": seed,
        "fit_seconds": round(fit_time, 3),
        "val_predict_seconds": round(pred_time, 3),
        **metrics,
    }
    return record, pipeline, val_scores


def main():
    cfg_path = Path("configs/tree_search.yaml")
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    seed = int(cfg.get("seed", 42))

    train_df, val_df, _, feature_cols, _ = load_modeling_splits()
    X_train, y_train = train_df[feature_cols], train_df["target"].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df["target"].to_numpy()

    records = []

    # 1. Dummy benchmark
    dummy_pipe = build_tree_pipeline(DummyClassifier(strategy="most_frequent"))
    rec, _, _ = evaluate_candidate(
        "dummy_most_frequent", "dummy", {"strategy": "most_frequent"}, dummy_pipe, X_train, y_train, X_val, y_val, seed
    )
    records.append(rec)

    # 2. Decision Tree trials (entropy + pre-pruning + ccp_alpha)
    dt_candidates = [
        {"criterion": "entropy", "max_depth": 4, "min_samples_leaf": 50, "class_weight": "balanced", "ccp_alpha": 0.0},
        {"criterion": "entropy", "max_depth": 6, "min_samples_leaf": 50, "class_weight": "balanced", "ccp_alpha": 0.0},
        {"criterion": "entropy", "max_depth": 8, "min_samples_leaf": 50, "class_weight": "balanced", "ccp_alpha": 0.0},
        {"criterion": "entropy", "max_depth": 12, "min_samples_leaf": 100, "class_weight": "balanced", "ccp_alpha": 0.0},
        {"criterion": "entropy", "max_depth": None, "min_samples_leaf": 50, "class_weight": "balanced", "ccp_alpha": 0.0001},
        {"criterion": "entropy", "max_depth": None, "min_samples_leaf": 50, "class_weight": "balanced", "ccp_alpha": 0.0005},
        {"criterion": "entropy", "max_depth": 8, "min_samples_leaf": 50, "class_weight": "balanced", "ccp_alpha": 0.0001},
    ]

    best_dt_score = -1.0
    best_dt_pipe = None
    best_dt_scores = None
    best_dt_id = ""

    for idx, params in enumerate(dt_candidates, start=1):
        pipe = build_tree_pipeline(DecisionTreeClassifier(random_state=seed, **params))
        rec, fitted, val_scores = evaluate_candidate(
            f"dt_{idx:02d}", "decision_tree", params, pipe, X_train, y_train, X_val, y_val, seed
        )
        records.append(rec)
        print(f"[{rec['experiment_id']}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({rec['fit_seconds']}s)", flush=True)
        if rec["pr_auc"] > best_dt_score:
            best_dt_score = rec["pr_auc"]
            best_dt_pipe = fitted
            best_dt_scores = val_scores
            best_dt_id = rec["experiment_id"]

    # 3. Random Forest trials (kept fast and reproducible for 613k rows)
    rf_candidates = [
        {"n_estimators": 60, "max_depth": 8, "min_samples_leaf": 25, "max_features": "sqrt", "class_weight": "balanced_subsample", "n_jobs": -1},
        {"n_estimators": 80, "max_depth": 12, "min_samples_leaf": 25, "max_features": "sqrt", "class_weight": "balanced_subsample", "n_jobs": -1},
        {"n_estimators": 80, "max_depth": 14, "min_samples_leaf": 50, "max_features": "sqrt", "class_weight": "balanced_subsample", "n_jobs": -1},
    ]

    best_rf_score = -1.0
    best_rf_pipe = None
    best_rf_scores = None
    best_rf_id = ""

    for idx, params in enumerate(rf_candidates, start=1):
        pipe = build_tree_pipeline(RandomForestClassifier(random_state=seed, **params))
        rec, fitted, val_scores = evaluate_candidate(
            f"rf_{idx:02d}", "random_forest", params, pipe, X_train, y_train, X_val, y_val, seed
        )
        records.append(rec)
        print(f"[{rec['experiment_id']}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({rec['fit_seconds']}s)", flush=True)
        if rec["pr_auc"] > best_rf_score:
            best_rf_score = rec["pr_auc"]
            best_rf_pipe = fitted
            best_rf_scores = val_scores
            best_rf_id = rec["experiment_id"]

    # Save artifacts
    Path("reports").mkdir(parents=True, exist_ok=True)
    Path("models").mkdir(parents=True, exist_ok=True)
    Path("data/predictions").mkdir(parents=True, exist_ok=True)

    exp_df = pd.DataFrame(records)
    exp_df.to_csv("reports/tree_experiments.csv", index=False)

    joblib.dump(best_dt_pipe, "models/best_decision_tree.joblib")
    joblib.dump(best_rf_pipe, "models/best_random_forest.joblib")

    val_pred_df = val_df[["machineID", "prediction_time", "target"]].copy()
    val_pred_df["dt_score"] = best_dt_scores
    val_pred_df["rf_score"] = best_rf_scores
    val_pred_df.to_csv("data/predictions/tree_validation_scores.csv", index=False)

    # Permutation importance on held-out validation (15k rows, 3 repeats for speed)
    rng = np.random.default_rng(seed)
    val_sample_idx = rng.choice(len(X_val), size=min(15000, len(X_val)), replace=False)
    X_val_sub = X_val.iloc[val_sample_idx]
    y_val_sub = y_val[val_sample_idx]

    perm_rf = permutation_importance(
        best_rf_pipe,
        X_val_sub,
        y_val_sub,
        scoring="average_precision",
        n_repeats=3,
        random_state=seed,
        n_jobs=-1,
    )
    rf_imp = pd.DataFrame(
        {
            "feature": feature_cols,
            "impurity_importance": best_rf_pipe.named_steps["model"].feature_importances_,
            "perm_importance_mean": perm_rf.importances_mean,
            "perm_importance_std": perm_rf.importances_std,
        }
    ).sort_values("perm_importance_mean", ascending=False)

    dt_imp = pd.DataFrame(
        {
            "feature": feature_cols,
            "dt_impurity_importance": best_dt_pipe.named_steps["model"].feature_importances_,
        }
    ).sort_values("dt_impurity_importance", ascending=False)

    top_rf = rf_imp.head(12).to_markdown(index=False)
    top_dt = dt_imp.head(10).to_markdown(index=False)

    importance_md = f"""# Tree Feature Importance Analysis

- **Best Decision Tree:** `{best_dt_id}` (Val PR-AUC = {best_dt_score:.4f})
- **Best Random Forest:** `{best_rf_id}` (Val PR-AUC = {best_rf_score:.4f})
- **Permutation importance** was computed on a 15,000-row held-out validation sample using `average_precision` (3 repeats).

## Top Random Forest Features (Permutation Importance on Validation)

{top_rf}

## Top Decision Tree Features (Entropy Impurity Reduction)

{top_dt}

## Interpretation and Limitations

- Impurity-based feature importance favors high-cardinality continuous features and is measured on training splits; permutation importance on held-out validation data gives a more honest measure of predictive contribution.
- Correlated 24h rolling features (e.g., `volt_mean_24h` and `volt`) share importance when permuted individually, so individual permutation drops may underestimate a sensor group's total contribution.
- Feature importance reflects association within this synthetic dataset and should not be interpreted as causal root-cause proof.
"""
    Path("reports/importance_analysis.md").write_text(importance_md, encoding="utf-8")
    print(f"Saved best_decision_tree ({best_dt_id}) and best_random_forest ({best_rf_id}).")


if __name__ == "__main__":
    main()
