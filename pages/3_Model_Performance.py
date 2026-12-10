from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Model Performance", layout="wide")
st.title("03 / Model Performance")
st.caption("Offline evaluation metrics from saved repository reports. Temporal test and 20-machine holdout are separate protocols.")

comp_path = Path("reports/model_comparison.csv")
if comp_path.is_file():
    comp_df = pd.read_csv(comp_path)
    st.subheader("Temporal Test Split Comparison (Original 100-Machine Split)")
    test_df = comp_df[comp_df["split"] == "test"].drop(columns=["split"])
    st.dataframe(test_df, use_container_width=True, hide_index=True)
else:
    st.warning("`reports/model_comparison.csv` not found.")

holdout_path = Path("reports/machine_holdout_metrics.csv")
if holdout_path.is_file():
    st.subheader("Separate Unseen-Machine Holdout (80 Dev / 20 Held-Out Machines)")
    st.dataframe(pd.read_csv(holdout_path), use_container_width=True, hide_index=True)
else:
    st.warning("`reports/machine_holdout_metrics.csv` not found.")

col1, col2 = st.columns(2)
roc_img = Path("figures/roc_pr_confusion/roc_curves_test.png")
pr_img = Path("figures/roc_pr_confusion/pr_curves_test.png")
cm_img = Path("figures/roc_pr_confusion/confusion_matrices_test.png")

if roc_img.is_file():
    col1.image(str(roc_img), caption="ROC Curves (Test)", use_container_width=True)
if pr_img.is_file():
    col2.image(str(pr_img), caption="Precision-Recall Curves (Test)", use_container_width=True)
if cm_img.is_file():
    st.image(str(cm_img), caption="Confusion Matrices (Test)", use_container_width=True)

st.info(
    "Caveats: The Microsoft Azure Predictive Maintenance dataset is synthetic. "
    "98.47% is Average Precision (PR-AUC), not accuracy, and raw SVM decision scores are uncalibrated margins."
)
