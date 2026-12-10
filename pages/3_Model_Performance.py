import pandas as pd
import streamlit as st

from dashboard.charts import plot_model_comparison_bar
from dashboard.components import init_page, render_kpi_cards, render_sidebar_context
from dashboard.config import COLORS, ROC_PR_DIR, SHAP_PATH
from dashboard.data_service import (
    get_comparison_report,
    get_holdout_report,
    load_dashboard_data,
)

init_page("Model Performance — Azure PdM")
df, meta = load_dashboard_data()
render_sidebar_context(meta, df)

st.title("05 / Offline Model Performance")
st.caption("Published repository evaluation reports. Temporal test and 20-machine unseen holdout are separate protocols.")

comp_df = get_comparison_report()
holdout_df = get_holdout_report()

if comp_df.empty:
    st.warning("`reports/model_comparison.csv` not found.")
    st.stop()

test_df = comp_df[comp_df["split"] == "test"].drop(columns=["split"]).reset_index(drop=True)
models = test_df["model"].tolist()
default_idx = models.index("Random Forest") if "Random Forest" in models else 0

c1, c2 = st.columns([1.2, 1.2])
selected_model = c1.selectbox("Selected model (temporal test)", models, index=default_idx)
chart_metric = c2.selectbox("Comparison chart metric", ["pr_auc", "f1", "roc_auc", "precision", "recall"], index=0)

row = test_df[test_df["model"] == selected_model].iloc[0]
render_kpi_cards(
    [
        {"label": "PR-AUC (AP)", "value": f"{row['pr_auc'] * 100:.2f}%", "sub": "Average precision (not accuracy)", "color": COLORS["below"]},
        {"label": "F1 score", "value": f"{row['f1'] * 100:.2f}%", "sub": f"Frozen thr: {row['threshold']:.4f}", "color": COLORS["primary"]},
        {"label": "Recall", "value": f"{row['recall'] * 100:.2f}%", "sub": f"Precision: {row['precision'] * 100:.2f}%"},
        {"label": "Event recall", "value": f"{row['event_recall'] * 100:.0f}%", "sub": f"{int(row['detected_events'])} / {int(row['total_failure_events'])} events"},
        {"label": "Mean lead time", "value": f"{row['mean_lead_time_hours']:.2f}h", "sub": f"False alerts: {row['false_alerts_per_1k_hours']:.2f}/1k h"},
    ]
)

left, right = st.columns([1.3, 1])
left.plotly_chart(plot_model_comparison_bar(test_df, metric=chart_metric), use_container_width=True)

with right:
    st.subheader(f"{selected_model} Confusion Matrix (Test)")
    cm_df = pd.DataFrame(
        {
            "Predicted Normal (0)": [int(row["tn"]), int(row["fn"])],
            "Predicted Alert (1)": [int(row["fp"]), int(row["tp"])],
        },
        index=["Actual Normal (0)", "Actual Failure Risk (1)"],
    )
    st.dataframe(cm_df, use_container_width=True)

st.subheader("Full Temporal Test Comparison")
st.dataframe(test_df, use_container_width=True, hide_index=True)

if not holdout_df.empty:
    st.subheader("Separate Unseen-Machine Holdout (80 Dev / 20 Held-Out Machines)")
    st.caption("Trained on 80 development machines and evaluated on 20 unseen machines in the test period (separate from the 100-machine temporal test above).")
    st.dataframe(holdout_df, use_container_width=True, hide_index=True)

roc_img = ROC_PR_DIR / "roc_curves_test.png"
pr_img = ROC_PR_DIR / "pr_curves_test.png"
cm_img = ROC_PR_DIR / "confusion_matrices_test.png"

with st.expander("Published Evaluation Curves & Global SHAP", expanded=False):
    col_a, col_b = st.columns(2)
    if roc_img.is_file():
        col_a.image(str(roc_img), caption="ROC Curves (Test)", use_container_width=True)
    if pr_img.is_file():
        col_b.image(str(pr_img), caption="Precision-Recall Curves (Test)", use_container_width=True)
    if cm_img.is_file():
        st.image(str(cm_img), caption="Confusion Matrices (Test)", use_container_width=True)
    if SHAP_PATH.is_file():
        st.image(str(SHAP_PATH), caption="Global SHAP Summary (300-row Test Sample)", use_container_width=True)

st.info(
    "PR-AUC is not accuracy. All results come from the synthetic Kaggle Azure Predictive Maintenance dataset "
    "with no external industrial validation."
)
