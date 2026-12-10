from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.pipeline import Pipeline

from pm.data_loader import load_modeling_splits
from pm.evaluation import (
    compute_event_metrics,
    compute_row_metrics,
    extract_continuous_scores,
    select_threshold_on_val,
)
from pm.trainer import load_artifact


def split_machines_80_20(df: pd.DataFrame, seed: int = 42) -> tuple[list[int], list[int]]:
    machines = df[["machineID", "model_model2", "model_model3", "model_model4"]].drop_duplicates("machineID").copy()
    machines["machine_model"] = np.where(
        machines["model_model2"] == 1,
        "model2",
        np.where(
            machines["model_model3"] == 1,
            "model3",
            np.where(machines["model_model4"] == 1, "model4", "model1"),
        ),
    )
    splitter = StratifiedShuffleSplit(n_splits=1, test_size=0.20, random_state=seed)
    dev_idx, hold_idx = next(splitter.split(machines, machines["machine_model"]))
    dev_ids = sorted(machines.iloc[dev_idx]["machineID"].tolist())
    holdout_ids = sorted(machines.iloc[hold_idx]["machineID"].tolist())
    return dev_ids, holdout_ids


def run_shap_summary(test_df: pd.DataFrame, feature_cols: list[str], seed: int = 42) -> None:
    rf_pipe, _ = load_artifact("models/best_random_forest.joblib")
    pos = test_df[test_df["target"] == 1].sample(n=150, random_state=seed)
    neg = test_df[test_df["target"] == 0].sample(n=150, random_state=seed)
    sample = pd.concat([pos, neg], ignore_index=True)

    X_imp = rf_pipe.steps[0][1].transform(sample[feature_cols])
    X_frame = pd.DataFrame(X_imp, columns=feature_cols)

    explainer = shap.TreeExplainer(rf_pipe.steps[-1][1])
    shap_values = explainer.shap_values(X_frame)
    if isinstance(shap_values, list):
        pos_shap = shap_values[1]
    elif shap_values.ndim == 3:
        pos_shap = shap_values[:, :, 1]
    else:
        pos_shap = shap_values

    Path("figures").mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(8, 5))
    shap.summary_plot(pos_shap, X_frame, max_display=12, show=False)
    plt.tight_layout()
    plt.savefig("figures/shap_summary_rf.png", dpi=150)
    plt.close()


def export_demo_sample(test_df: pd.DataFrame, holdout_ids: list[int]) -> None:
    sample_machines = holdout_ids[:10]
    demo_df = test_df[test_df["machineID"].isin(sample_machines)].copy()
    Path("demo_data").mkdir(parents=True, exist_ok=True)
    demo_df.to_parquet("demo_data/sample_features.parquet", index=False)
    print(f"Exported demo_data/sample_features.parquet ({len(demo_df):,} rows, {len(sample_machines)} machines)")


def main():
    cfg = yaml.safe_load(Path("configs/tree_search.yaml").read_text(encoding="utf-8"))
    seed = int(cfg["seed"])
    rf_cfg = next(t for t in cfg["random_forest"]["trials"] if t["id"] == "rf_02")
    rf_params = {k: v for k, v in rf_cfg.items() if k != "id"}

    train_df, val_df, test_df, feature_cols, failures_df = load_modeling_splits()
    dev_ids, holdout_ids = split_machines_80_20(train_df, seed=seed)

    dev_train = train_df[train_df["machineID"].isin(dev_ids)]
    dev_val = val_df[val_df["machineID"].isin(dev_ids)]
    hold_test = test_df[test_df["machineID"].isin(holdout_ids)]

    pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("model", RandomForestClassifier(random_state=seed, **rf_params)),
        ]
    )
    pipe.fit(dev_train[feature_cols], dev_train["target"].to_numpy())

    dev_val_scores = extract_continuous_scores(pipe, dev_val[feature_cols])
    thr, _ = select_threshold_on_val(dev_val["target"].to_numpy(), dev_val_scores, metric="f1")

    hold_test_scores = extract_continuous_scores(pipe, hold_test[feature_cols])
    row_m = compute_row_metrics(hold_test["target"].to_numpy(), hold_test_scores, thr)
    evt_m = compute_event_metrics(hold_test, hold_test_scores, thr, failures_df, horizon_hours=24)

    result_df = pd.DataFrame([{"protocol": "80_dev_20_unseen_machines_test", **row_m, **evt_m}])
    Path("reports").mkdir(parents=True, exist_ok=True)
    result_df.to_csv("reports/machine_holdout_metrics.csv", index=False)

    md = f"""# Unseen-Machine Generalization & SHAP Analysis

## Protocol
- **Split:** 80 development machines / 20 held-out machines (stratified by `model1`–`model4`, seed={seed}).
- **Time discipline:** Fitted on `train` rows of the 80 development machines ({len(dev_train):,} rows), threshold selected on `val` rows of those 80 machines (`thr = {thr:.4f}`), evaluated on `test` rows of the 20 unseen machines ({len(hold_test):,} rows).
- **Held-out machine IDs:** `{holdout_ids}`

## Unseen-Machine Test Results (`rf_02`)

{result_df.to_markdown(index=False, floatfmt=".4f")}

## Local Explanations (SHAP)
- Computed `TreeExplainer` SHAP values on a balanced 300-row test sample (150 positive, 150 negative) from `models/best_random_forest.joblib`.
- Saved plot: `figures/shap_summary_rf.png`.
"""
    Path("reports/machine_holdout_evaluation.md").write_text(md, encoding="utf-8")
    print(result_df[["pr_auc", "roc_auc", "f1", "precision", "recall", "event_recall", "mean_lead_time_hours"]].to_string(index=False))

    run_shap_summary(test_df, feature_cols, seed=seed)
    export_demo_sample(test_df, holdout_ids)


if __name__ == "__main__":
    main()
