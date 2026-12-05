"""Shared row-level and event-level evaluation utilities."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def extract_continuous_scores(estimator, X) -> np.ndarray:
    """Return continuous positive-class scores from predict_proba or decision_function."""
    if hasattr(estimator, "predict_proba"):
        proba = estimator.predict_proba(X)
        return np.asarray(proba[:, 1], dtype=float)
    if hasattr(estimator, "decision_function"):
        return np.asarray(estimator.decision_function(X), dtype=float)
    raise TypeError(f"Estimator {type(estimator).__name__} has neither predict_proba nor decision_function")


def select_threshold_on_val(
    y_val: np.ndarray,
    scores_val: np.ndarray,
    metric: str = "f1",
) -> tuple[float, float]:
    """Select classification threshold on validation data only."""
    y_val = np.asarray(y_val, dtype=int)
    scores_val = np.asarray(scores_val, dtype=float)

    precisions, recalls, thresholds = precision_recall_curve(y_val, scores_val)
    if len(thresholds) == 0:
        return 0.5, 0.0

    # precision_recall_curve returns len(thresholds) + 1 elements for precision/recall
    p = precisions[:-1]
    r = recalls[:-1]
    if metric == "f1":
        denom = np.where((p + r) > 0, p + r, 1.0)
        values = np.where((p + r) > 0, 2.0 * p * r / denom, 0.0)
    elif metric == "f2":
        denom = np.where((4.0 * p + r) > 0, 4.0 * p + r, 1.0)
        values = np.where((4.0 * p + r) > 0, 5.0 * p * r / denom, 0.0)
    else:
        raise ValueError(f"Unsupported threshold selection metric: {metric}")

    best_idx = int(np.argmax(values))
    return float(thresholds[best_idx]), float(values[best_idx])


def compute_row_metrics(
    y_true: np.ndarray,
    scores: np.ndarray,
    threshold: float,
) -> dict[str, float | int]:
    """Compute row-level classification metrics from continuous scores and threshold."""
    y_true = np.asarray(y_true, dtype=int)
    scores = np.asarray(scores, dtype=float)
    y_pred = (scores >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, scores)) if len(np.unique(y_true)) > 1 else float("nan"),
        "pr_auc": float(average_precision_score(y_true, scores)) if len(np.unique(y_true)) > 1 else float("nan"),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def compute_event_metrics(
    keys_df: pd.DataFrame,
    scores: np.ndarray,
    threshold: float,
    failures_df: pd.DataFrame,
    horizon_hours: int = 24,
) -> dict[str, float | int]:
    """Evaluate event-level early warning detection on independent failure events.

    Simultaneous component failures at the same ``(machineID, datetime)`` are
    grouped into a single failure event, matching the any-component target.
    An event is detected if at least one prediction in ``[T_fail - horizon, T_fail)``
    reaches ``threshold``.
    """
    preds = keys_df[["machineID", "prediction_time"]].copy()
    preds["prediction_time"] = pd.to_datetime(preds["prediction_time"])
    preds["alert"] = np.asarray(scores, dtype=float) >= threshold

    events = failures_df[["machineID", "datetime"]].drop_duplicates().copy()
    events["datetime"] = pd.to_datetime(events["datetime"])

    horizon = pd.Timedelta(hours=horizon_hours)
    preds_by_machine = {
        m: grp.sort_values("prediction_time")
        for m, grp in preds.groupby("machineID", sort=False)
    }

    total_events = 0
    detected_events = 0
    lead_times: list[float] = []
    covered_alert_indices: set[int] = set()

    for _, row in events.iterrows():
        machine = row["machineID"]
        fail_time = row["datetime"]
        m_preds = preds_by_machine.get(machine)
        if m_preds is None or m_preds.empty:
            continue

        window_mask = (
            (m_preds["prediction_time"] >= fail_time - horizon)
            & (m_preds["prediction_time"] < fail_time)
        )
        window_rows = m_preds.loc[window_mask]
        if window_rows.empty:
            continue

        total_events += 1
        alerts = window_rows.loc[window_rows["alert"]]
        if not alerts.empty:
            detected_events += 1
            first_alert_time = alerts["prediction_time"].iloc[0]
            lead_times.append((fail_time - first_alert_time).total_seconds() / 3600.0)
            covered_alert_indices.update(alerts.index.tolist())

    all_alerts = preds.index[preds["alert"]].tolist()
    false_alert_hours = int(sum(1 for idx in all_alerts if idx not in covered_alert_indices))
    total_hours = len(preds)

    return {
        "total_failure_events": int(total_events),
        "detected_events": int(detected_events),
        "event_recall": float(detected_events / total_events) if total_events > 0 else 0.0,
        "mean_lead_time_hours": float(np.mean(lead_times)) if lead_times else 0.0,
        "median_lead_time_hours": float(np.median(lead_times)) if lead_times else 0.0,
        "false_alert_hours": false_alert_hours,
        "false_alerts_per_1k_hours": float(1000.0 * false_alert_hours / total_hours) if total_hours > 0 else 0.0,
    }


def plot_roc_pr_confusion(
    model_scores: dict[str, np.ndarray],
    y_true: np.ndarray,
    thresholds: dict[str, float],
    out_dir: str | Path = "figures/roc_pr_confusion",
    split_name: str = "test",
) -> None:
    """Save ROC curve, Precision-Recall curve, and confusion matrix plots."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    y_true = np.asarray(y_true, dtype=int)

    # 1. ROC curves
    fig, ax = plt.subplots(figsize=(7, 5))
    for name, scores in model_scores.items():
        fpr, tpr, _ = roc_curve(y_true, scores)
        auc_val = roc_auc_score(y_true, scores)
        ax.plot(fpr, tpr, label=f"{name} (AUC = {auc_val:.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Random")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title(f"ROC Curves ({split_name} split)")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path / f"roc_curves_{split_name}.png", dpi=150)
    plt.close(fig)

    # 2. PR curves
    fig, ax = plt.subplots(figsize=(7, 5))
    baseline_rate = float(np.mean(y_true))
    for name, scores in model_scores.items():
        precision, recall, _ = precision_recall_curve(y_true, scores)
        ap_val = average_precision_score(y_true, scores)
        ax.plot(recall, precision, label=f"{name} (AP = {ap_val:.4f})")
    ax.axhline(baseline_rate, color="k", linestyle="--", alpha=0.5, label=f"Prevalence ({baseline_rate:.4f})")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title(f"Precision-Recall Curves ({split_name} split)")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path / f"pr_curves_{split_name}.png", dpi=150)
    plt.close(fig)

    # 3. Confusion matrices
    n_models = len(model_scores)
    fig, axes = plt.subplots(1, n_models, figsize=(5 * n_models, 4))
    if n_models == 1:
        axes = [axes]
    for ax, (name, scores) in zip(axes, model_scores.items()):
        thr = thresholds[name]
        y_pred = (np.asarray(scores) >= thr).astype(int)
        cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
        im = ax.imshow(cm, cmap="Blues")
        ax.set_title(f"{name}\n(thr={thr:.4f})")
        ax.set_xticks([0, 1], labels=["No Fail", "Fail"])
        ax.set_yticks([0, 1], labels=["No Fail", "Fail"])
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        for i in range(2):
            for j in range(2):
                color = "white" if cm[i, j] > cm.max() / 2 else "black"
                ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center", color=color)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.suptitle(f"Confusion Matrices ({split_name} split)")
    fig.tight_layout()
    fig.savefig(out_path / f"confusion_matrices_{split_name}.png", dpi=150)
    plt.close(fig)
