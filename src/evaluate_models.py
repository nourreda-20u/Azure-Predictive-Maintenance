from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier

from pm.data_loader import load_modeling_splits
from pm.evaluation import (
    compute_event_metrics,
    compute_row_metrics,
    extract_continuous_scores,
    plot_roc_pr_confusion,
    select_threshold_on_val,
)
from pm.trainer import load_artifact, predict_with_artifact


def main():
    train_df, val_df, test_df, feature_cols, failures_df = load_modeling_splits()
    X_train, y_train = train_df[feature_cols], train_df["target"].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df["target"].to_numpy()
    X_test, y_test = test_df[feature_cols], test_df["target"].to_numpy()

    dummy = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
    dummy_val_scores = extract_continuous_scores(dummy, X_val)
    dummy_thr, _ = select_threshold_on_val(y_val, dummy_val_scores, metric="f1")

    artifact_paths = {
        "Decision Tree": "models/best_decision_tree.joblib",
        "Random Forest": "models/best_random_forest.joblib",
        "SVM": "models/best_svm.joblib",
    }

    val_scores_map: dict[str, np.ndarray] = {"Dummy (Most Frequent)": dummy_val_scores}
    test_scores_map: dict[str, np.ndarray] = {"Dummy (Most Frequent)": extract_continuous_scores(dummy, X_test)}
    thresholds: dict[str, float] = {"Dummy (Most Frequent)": dummy_thr}

    for name, path in artifact_paths.items():
        pipe, meta = load_artifact(path)
        val_scores, _ = predict_with_artifact(pipe, meta, val_df)
        test_scores, _ = predict_with_artifact(pipe, meta, test_df)
        val_scores_map[name] = val_scores
        test_scores_map[name] = test_scores
        thresholds[name] = float(meta["threshold"])

    comparison_rows = []
    for name, val_scores in val_scores_map.items():
        thr = thresholds[name]
        for split_name, split_df, y_true, scores in [
            ("val", val_df, y_val, val_scores),
            ("test", test_df, y_test, test_scores_map[name]),
        ]:
            row_m = compute_row_metrics(y_true, scores, thr)
            evt_m = compute_event_metrics(split_df, scores, thr, failures_df, horizon_hours=24)
            comparison_rows.append({"model": name, "split": split_name, **row_m, **evt_m})

    comp_df = pd.DataFrame(comparison_rows)
    Path("reports").mkdir(parents=True, exist_ok=True)
    comp_df.to_csv("reports/model_comparison.csv", index=False)

    trained_names = list(artifact_paths.keys())
    plot_roc_pr_confusion(
        {k: val_scores_map[k] for k in trained_names},
        y_val,
        {k: thresholds[k] for k in trained_names},
        out_dir="figures/roc_pr_confusion",
        split_name="val",
    )
    plot_roc_pr_confusion(
        {k: test_scores_map[k] for k in trained_names},
        y_test,
        {k: thresholds[k] for k in trained_names},
        out_dir="figures/roc_pr_confusion",
        split_name="test",
    )

    val_trained = comp_df[(comp_df["split"] == "val") & (comp_df["model"].isin(trained_names))]
    best_model_name = val_trained.sort_values("pr_auc", ascending=False).iloc[0]["model"]
    best_test_scores = test_scores_map[best_model_name]
    best_thr = thresholds[best_model_name]

    test_eval_df = test_df[["machineID", "prediction_time", "target", "model_model2", "model_model3", "model_model4"]].copy()
    test_eval_df["machine_model"] = np.where(
        test_eval_df["model_model2"] == 1,
        "model2",
        np.where(
            test_eval_df["model_model3"] == 1,
            "model3",
            np.where(test_eval_df["model_model4"] == 1, "model4", "model1"),
        ),
    )

    cohort_rows = []
    for cohort, grp in test_eval_df.groupby("machine_model"):
        idx = grp.index.to_numpy()
        m = compute_row_metrics(y_test[idx], best_test_scores[idx], best_thr)
        cohort_rows.append(
            {
                "machine_model": cohort,
                "rows": len(grp),
                "positives": int(grp["target"].sum()),
                "precision": round(m["precision"], 4),
                "recall": round(m["recall"], 4),
                "f1": round(m["f1"], 4),
                "pr_auc": round(m["pr_auc"], 4),
                "roc_auc": round(m["roc_auc"], 4),
            }
        )
    cohort_df = pd.DataFrame(cohort_rows).sort_values("machine_model")

    val_table = comp_df[comp_df["split"] == "val"].drop(columns=["split"]).to_markdown(index=False, floatfmt=".4f")
    test_table = comp_df[comp_df["split"] == "test"].drop(columns=["split"]).to_markdown(index=False, floatfmt=".4f")
    cohort_table = cohort_df.to_markdown(index=False)

    final_md = f"""# Final Model Evaluation Report

## Evaluation Protocol
- **Dataset:** `data/processed/ml_features.parquet` + `data/raw/PdM_failures.csv` + `data/processed/split_manifest.csv`
- **Eligible split sizes (after dropping 2,400 tail rows with incomplete 24h forward horizon in test):**
  - `train`: {len(train_df):,} rows ({int(y_train.sum()):,} positive, {100*y_train.mean():.2f}%)
  - `val`: {len(val_df):,} rows ({int(y_val.sum()):,} positive, {100*y_val.mean():.2f}%)
  - `test`: {len(test_df):,} rows ({int(y_test.sum()):,} positive, {100*y_test.mean():.2f}%)
- **Leakage controls:** Preprocessing fitted on `train` only; 24-hour purge gap between splits; decision thresholds saved in model metadata from `val` only; `test` evaluated once.

## Validation Results (Threshold Selection Split)

{val_table}

## Untouched Test Results (Final Comparison)

{test_table}

## Selected Best Model: **{best_model_name}**
- Selected based on highest validation PR-AUC (`Average Precision`).
- Saved validation threshold `{best_thr:.4f}` loaded directly from model artifact metadata.

## Error Analysis by Machine Model Cohort ({best_model_name} on Test)

{cohort_table}

## Visual Diagnostics
- `figures/roc_pr_confusion/roc_curves_val.png` & `roc_curves_test.png`
- `figures/roc_pr_confusion/pr_curves_val.png` & `pr_curves_test.png`
- `figures/roc_pr_confusion/confusion_matrices_val.png` & `confusion_matrices_test.png`

## Limitations & Operational Tradeoffs
- **Missed failures vs. false alerts:** Lowering the threshold catches failures earlier at the cost of more false-alert machine-hours.
- **Synthetic dataset:** Results reflect the Kaggle Azure Predictive Maintenance simulation; sensor units and real-world maintenance costs are unspecified.
- **24-hour horizon:** Predictions indicate elevated risk of *any* component failing within `(T, T+24h]`, not exact failure hour.
"""
    Path("reports/final_evaluation.md").write_text(final_md, encoding="utf-8")
    print("Saved reports/model_comparison.csv, reports/final_evaluation.md, and figures.")


if __name__ == "__main__":
    main()
