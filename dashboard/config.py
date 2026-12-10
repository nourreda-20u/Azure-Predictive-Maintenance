from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"

MODEL_PATH = REPO_ROOT / "models" / "best_random_forest.joblib"
SAMPLE_PATH = REPO_ROOT / "demo_data" / "sample_features.parquet"
COMPARISON_PATH = REPO_ROOT / "reports" / "model_comparison.csv"
HOLDOUT_PATH = REPO_ROOT / "reports" / "machine_holdout_metrics.csv"
SHAP_PATH = REPO_ROOT / "figures" / "shap_summary_rf.png"
ROC_PR_DIR = REPO_ROOT / "figures" / "roc_pr_confusion"

COLORS = {
    "sidebar_bg": "#0F1625",
    "sidebar_hover": "#182236",
    "sidebar_active": "rgba(56, 189, 248, 0.14)",
    "sidebar_border": "#1E293B",
    "primary": "#38BDF8",
    "primary_soft": "#0EA5E9",
    "light_blue": "rgba(56, 189, 248, 0.12)",
    "bg": "#0B101B",
    "card": "#131C2E",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "border": "#1E293B",
    "grid": "rgba(148, 163, 184, 0.12)",
    "alert": "#F43F5E",
    "alert_bg": "rgba(244, 63, 94, 0.14)",
    "warning": "#F59E0B",
    "warning_bg": "rgba(245, 158, 11, 0.14)",
    "below": "#38BDF8",
    "below_bg": "rgba(56, 189, 248, 0.12)",
}

SENSORS = ("volt", "rotate", "pressure", "vibration")
HISTORY_WINDOWS = {"Last 24 hours": 24, "Last 72 hours": 72, "Last 7 days": 168}
