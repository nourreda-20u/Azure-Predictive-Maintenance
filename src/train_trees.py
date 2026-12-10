from pathlib import Path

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
from pm.trainer import run_trial, save_artifact


def build_tree_pipeline(estimator) -> Pipeline:
    return Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("model", estimator),
        ]
    )


def load_config(path: str | Path = "configs/tree_search.yaml") -> dict:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    for key in ("seed", "prediction_horizon_hours", "decision_tree", "random_forest"):
        if key not in cfg:
            raise ValueError(f"Missing required key in {path}: {key}")
    return cfg


def main():
    cfg = load_config()
    seed = int(cfg["seed"])
    horizon = int(cfg["prediction_horizon_hours"])

    train_df, val_df, _, feature_cols, _ = load_modeling_splits(horizon_hours=horizon)
    X_train, y_train = train_df[feature_cols], train_df["target"].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df["target"].to_numpy()

    records = []

    dummy_rec, _, _ = run_trial(
        "dummy_most_frequent",
        "dummy",
        {"strategy": "most_frequent"},
        build_tree_pipeline(DummyClassifier(strategy="most_frequent")),
        X_train,
        y_train,
        X_val,
        y_val,
        seed,
    )
    records.append(dummy_rec)

    best_dt = {"score": -1.0}
    for trial in cfg["decision_tree"]["trials"]:
        exp_id = trial["id"]
        params = {k: v for k, v in trial.items() if k != "id"}
        pipe = build_tree_pipeline(DecisionTreeClassifier(random_state=seed, **params))
        rec, fitted, val_scores = run_trial(exp_id, "decision_tree", params, pipe, X_train, y_train, X_val, y_val, seed)
        records.append(rec)
        print(f"[{exp_id}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({rec['fit_seconds']}s)", flush=True)
        if rec["pr_auc"] > best_dt["score"]:
            best_dt = {"score": rec["pr_auc"], "pipe": fitted, "scores": val_scores, "rec": rec}

    best_rf = {"score": -1.0}
    for trial in cfg["random_forest"]["trials"]:
        exp_id = trial["id"]
        params = {k: v for k, v in trial.items() if k != "id"}
        pipe = build_tree_pipeline(RandomForestClassifier(random_state=seed, **params))
        rec, fitted, val_scores = run_trial(exp_id, "random_forest", params, pipe, X_train, y_train, X_val, y_val, seed)
        records.append(rec)
        print(f"[{exp_id}] PR-AUC={rec['pr_auc']:.4f} ROC-AUC={rec['roc_auc']:.4f} F1={rec['f1']:.4f} ({rec['fit_seconds']}s)", flush=True)
        if rec["pr_auc"] > best_rf["score"]:
            best_rf = {"score": rec["pr_auc"], "pipe": fitted, "scores": val_scores, "rec": rec}

    Path("reports").mkdir(parents=True, exist_ok=True)
    Path("data/predictions").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv("reports/tree_experiments.csv", index=False)

    save_artifact(
        best_dt["pipe"],
        "models/best_decision_tree.joblib",
        feature_cols=feature_cols,
        threshold=best_dt["rec"]["threshold"],
        model_version=best_dt["rec"]["experiment_id"],
        seed=seed,
        horizon_hours=horizon,
        val_metrics={k: best_dt["rec"][k] for k in ("pr_auc", "roc_auc", "f1", "precision", "recall")},
    )
    save_artifact(
        best_rf["pipe"],
        "models/best_random_forest.joblib",
        feature_cols=feature_cols,
        threshold=best_rf["rec"]["threshold"],
        model_version=best_rf["rec"]["experiment_id"],
        seed=seed,
        horizon_hours=horizon,
        val_metrics={k: best_rf["rec"][k] for k in ("pr_auc", "roc_auc", "f1", "precision", "recall")},
    )

    val_pred_df = val_df[["machineID", "prediction_time", "target"]].copy()
    val_pred_df["dt_score"] = best_dt["scores"]
    val_pred_df["rf_score"] = best_rf["scores"]
    val_pred_df.to_csv("data/predictions/tree_validation_scores.csv", index=False)

    rng = np.random.default_rng(seed)
    idx = rng.choice(len(X_val), size=min(15000, len(X_val)), replace=False)
    perm_rf = permutation_importance(
        best_rf["pipe"],
        X_val.iloc[idx],
        y_val[idx],
        scoring="average_precision",
        n_repeats=3,
        random_state=seed,
        n_jobs=-1,
    )
    rf_imp = pd.DataFrame(
        {
            "feature": feature_cols,
            "impurity_importance": best_rf["pipe"].named_steps["model"].feature_importances_,
            "perm_importance_mean": perm_rf.importances_mean,
            "perm_importance_std": perm_rf.importances_std,
        }
    ).sort_values("perm_importance_mean", ascending=False)

    dt_imp = pd.DataFrame(
        {
            "feature": feature_cols,
            "dt_impurity_importance": best_dt["pipe"].named_steps["model"].feature_importances_,
        }
    ).sort_values("dt_impurity_importance", ascending=False)

    importance_md = f"""# Tree Feature Importance Analysis

- **Best Decision Tree:** `{best_dt['rec']['experiment_id']}` (Val PR-AUC = {best_dt['score']:.4f})
- **Best Random Forest:** `{best_rf['rec']['experiment_id']}` (Val PR-AUC = {best_rf['score']:.4f})
- **Permutation importance** was computed on a 15,000-row held-out validation sample using `average_precision` (3 repeats).

## Top Random Forest Features (Permutation Importance on Validation)

{rf_imp.head(12).to_markdown(index=False)}

## Top Decision Tree Features (Entropy Impurity Reduction)

{dt_imp.head(10).to_markdown(index=False)}

## Interpretation and Limitations

- Impurity-based feature importance favors high-cardinality continuous features and is measured on training splits; permutation importance on held-out validation data gives a more honest measure of predictive contribution.
- Correlated 24h rolling features share importance when permuted individually, so single-feature drops may underestimate a sensor group's combined contribution.
- Feature importance reflects association within this synthetic dataset and is not causal proof.
"""
    Path("reports/importance_analysis.md").write_text(importance_md, encoding="utf-8")
    print(f"Saved {best_dt['rec']['experiment_id']} and {best_rf['rec']['experiment_id']} with metadata.")


if __name__ == "__main__":
    main()
