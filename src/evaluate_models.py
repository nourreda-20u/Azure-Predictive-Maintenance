"""Shared comparable evaluation across Decision Tree, Random Forest, and SVM."""

from pathlib import Path

import joblib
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


def main():
    train_df, val_df, test_df, feature_cols, failures_df = load_modeling_splits()
    X_train, y_train = train_df[feature_cols], train_df["target"].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df["target"].to_numpy()
    X_test, y_test = test_df[feature_cols], test_df["target"].to_numpy()

    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(X_train, y_train)

    models = {
        "Dummy (Most Frequent)": dummy,
        "Decision Tree": joblib.load("models/best_decision_tree.joblib"),
        "Random Forest": joblib.load("models/best_random_forest.joblib"),
        "SVM": joblib.load("models/best_svm.joblib"),
    }

    val_scores_map: dict[str, np.ndarray] = {}
    test_scores_map: dict[str, np.ndarray] = {}
    thresholds: dict[str, float] = {}
    comparison_rows = []

    for name, model in models.items():
        val_scores = extract_continuous_scores(model, X_val)
        thr, _ = select_threshold_on_val(y_val, val_scores, metric="f1")
        test_scores = extract_continuous_scores(model, X_test)

        val_scores_map[name] = val_scores
        test_scores_map[name] = test_scores
        thresholds[name] = thr

        for split_name, split_df, y_true, scores in [
            ("val", val_df, y_val, val_scores),
            ("test", test_df, y_test, test_scores),
        ]:
            row_m = compute_row_metrics(y_true, scores, thr)
            evt_m = compute_event_metrics(split_df, scores, thr, failures_df, horizon_hours=24)
            comparison_rows.append({"model": name, "split": split_name, **row_m, **evt_m})

    comp_df = pd.DataFrame(comparison_rows)
    Path("reports").mkdir(parents=True, exist_ok=True)
    comp_df.to_csv("reports/model_comparison.csv", index=False)

    # Plot ROC, PR, and Confusion Matrices (excluding Dummy from confusion matrix clutter or keeping all 3 trained models)
    trained_names = ["Decision Tree", "Random Forest", "SVM"]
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

    # Identify best trained model on test PR-AUC / F1 (selected via val PR-AUC)
    val_trained = comp_df[(comp_df["split"] == "val") & (comp_df["model"].isin(trained_names))]
    best_model_name = val_trained.sort_values("pr_auc", ascending=False).iloc[0]["model"]

    # Error analysis by machine model type on test set for best model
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
- **Leakage controls:** Preprocessing/imputation/scaling fitted on `train` only; 24-hour purge gap between splits; decision thresholds chosen exclusively on `val` (maximizing F1); `test` evaluated once.

## Validation Results (Threshold Selection Split)

{val_table}

## Untouched Test Results (Final Comparison)

{test_table}

## Selected Best Model: **{best_model_name}**
- Selected based on highest validation PR-AUC (`Average Precision`), which is more informative than accuracy or ROC-AUC under ~2% positive class prevalence.
- Decision threshold `{best_thr:.4f}` was fixed on validation before touching the test split.

## Error Analysis by Machine Model Cohort ({best_model_name} on Test)

{cohort_table}

## Visual Diagnostics
- `figures/roc_pr_confusion/roc_curves_val.png` & `roc_curves_test.png`
- `figures/roc_pr_confusion/pr_curves_val.png` & `pr_curves_test.png`
- `figures/roc_pr_confusion/confusion_matrices_val.png` & `confusion_matrices_test.png`

## Limitations & Operational Tradeoffs
- **Missed failures vs. false alerts:** Lowering the threshold catches more failure events earlier (higher event recall and lead time) at the cost of more false-alert machine-hours.
- **Synthetic dataset:** Results reflect the Kaggle Azure Predictive Maintenance simulation; sensor units and real-world maintenance costs are not specified.
- **24-hour horizon:** Predictions indicate an increased risk of *any* component failing within `(T, T+24h]`, not exact failure hour or specific component diagnosis.
"""
    Path("reports/final_evaluation.md").write_text(final_md, encoding="utf-8")
    print("Saved reports/model_comparison.csv, reports/final_evaluation.md, and figures/roc_pr_confusion/*.png")
    print(comp_df[["model", "split", "pr_auc", "roc_auc", "f1", "precision", "recall", "event_recall", "mean_lead_time_hours"]].to_string(index=False))


if __name__ == "__main__":
    main()
