import streamlit as st

from dashboard.charts import plot_grouped_model_comparison
from dashboard.components import (
    init_page,
    render_kpi_cards,
    render_page_header,
    render_sidebar_context,
)
from dashboard.config import COLORS, ROC_PR_DIR, SHAP_PATH
from dashboard.data_service import (
    get_comparison_report,
    get_holdout_report,
    load_dashboard_data,
)

init_page("Model Performance — Azure Predictive Maintenance")
df, meta = load_dashboard_data()
render_sidebar_context(meta, df)

render_page_header(
    "Model Performance",
    "Offline evaluation metrics for the original temporal test split and the separate 20-machine unseen holdout.",
)

comp_df = get_comparison_report()
holdout_df = get_holdout_report()

if comp_df.empty:
    st.warning("`reports/model_comparison.csv` not found.")
    st.stop()

test_df = comp_df[comp_df["split"] == "test"].drop(columns=["split"]).reset_index(drop=True)
models = test_df["model"].tolist()
default_idx = models.index("Random Forest") if "Random Forest" in models else 0

c1, c2 = st.columns([1.2, 1.2])
protocol = c1.selectbox(
    "Evaluation Protocol",
    ["Temporal Test (Original 100-Machine Split)", "Unseen-Machine Holdout (80 Dev / 20 Held-Out)"],
)
is_temporal = protocol == "Temporal Test (Original 100-Machine Split)"
selected_model = c2.selectbox(
    "Model",
    models if is_temporal else ["Random Forest"],
    index=default_idx if is_temporal else 0,
    disabled=not is_temporal,
)

if protocol == "Temporal Test (Original 100-Machine Split)":
    row = test_df[test_df["model"] == selected_model].iloc[0]
    model_label = selected_model
else:
    if holdout_df.empty:
        st.warning("`reports/machine_holdout_metrics.csv` not found.")
        st.stop()
    row = holdout_df.iloc[0]
    model_label = "Random Forest (20-Machine)"

render_kpi_cards(
    [
        {"label": "Selected Model", "value": model_label.replace(" (Most Frequent)", ""), "sub": f"Frozen thr: {row['threshold']:.4f}", "icon": "≡"},
        {"label": "Test PR-AUC", "value": f"{row['pr_auc']:.3f}", "sub": "Average Precision (not accuracy)", "icon": "▲", "color": COLORS["primary"]},
        {"label": "Test F1", "value": f"{row['f1']:.3f}", "sub": f"Precision: {row['precision']:.3f}", "icon": "✓", "color": COLORS["below"], "icon_bg": COLORS["below_bg"], "icon_color": COLORS["below"]},
        {"label": "Recall", "value": f"{row['recall']:.3f}", "sub": "Positive machine-hours", "icon": "↻"},
        {"label": "Event Recall", "value": f"{row['event_recall']:.2f}", "sub": f"{int(row['detected_events'])} / {int(row['total_failure_events'])} events", "icon": "★"},
        {"label": "Mean Lead Time", "value": f"{row['mean_lead_time_hours']:.1f} h", "sub": f"False alerts: {row['false_alerts_per_1k_hours']:.2f}/1k h", "icon": "⏱"},
    ]
)

m_left, m_right = st.columns([1.35, 1.0])
m_left.plotly_chart(plot_grouped_model_comparison(test_df), width="stretch", config={"displayModeBar": False})

with m_right:
    tn, fp, fn, tp = int(row["tn"]), int(row["fp"]), int(row["fn"]), int(row["tp"])
    st.markdown(
        f"""
        <div class="panel-card" style="min-height: 340px;">
            <div class="panel-title">Confusion Matrix ({model_label})</div>
            <div class="table-wrap">
                <table class="styled-table" style="text-align:center; margin-top: 14px;">
                    <thead>
                        <tr><th>Actual / Pred</th><th style="text-align:center;">Normal (0)</th><th style="text-align:center;">Failure (1)</th></tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong>Normal (0)</strong></td>
                            <td style="background:rgba(56, 189, 248, 0.24); color:#F1F5F9; font-weight:700; font-size:1.05rem;">{tn:,}</td>
                            <td style="background:rgba(148, 163, 184, 0.10); color:#94A3B8; font-weight:600;">{fp:,}</td>
                        </tr>
                        <tr>
                            <td><strong>Failure (1)</strong></td>
                            <td style="background:rgba(244, 63, 94, 0.18); color:#F43F5E; font-weight:600;">{fn:,}</td>
                            <td style="background:rgba(56, 189, 248, 0.36); color:#F1F5F9; font-weight:700; font-size:1.05rem;">{tp:,}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
            <div class="kpi-sub" style="margin-top: 12px;">Row-level counts at frozen validation threshold ({row['threshold']:.4f}).</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

roc_img = ROC_PR_DIR / "roc_curves_test.png"
pr_img = ROC_PR_DIR / "pr_curves_test.png"
c_pr, c_roc = st.columns(2)
if pr_img.is_file():
    c_pr.image(str(pr_img), caption="Precision-Recall Curves (Temporal Test)", width="stretch")
if roc_img.is_file():
    c_roc.image(str(roc_img), caption="ROC Curves (Temporal Test)", width="stretch")

best_model = test_df.loc[test_df["pr_auc"].idxmax(), "model"]
summary_rows = []
for _, r in test_df.iterrows():
    is_best = r["model"] == best_model
    row_cls = ' class="row-highlight"' if is_best else ""
    badge = '<span class="pill-best">Best</span>' if is_best else ""
    summary_rows.append(
        f"<tr{row_cls}>"
        f"<td>{r['model']}{badge}</td>"
        f"<td>{float(r['pr_auc']):.3f}</td>"
        f"<td>{float(r['roc_auc']):.3f}</td>"
        f"<td>{float(r['f1']):.3f}</td>"
        f"<td>{float(r['recall']):.3f}</td>"
        f"<td>{float(r['precision']):.3f}</td>"
        f"<td>{float(r['event_recall']):.2f}</td>"
        f"<td>{float(r['mean_lead_time_hours']):.1f}h</td>"
        f"</tr>"
    )
st.markdown(
    f"""
    <div class="panel-card">
        <div class="panel-title">Evaluation Summary (Temporal Test)</div>
        <div class="table-wrap">
            <table class="styled-table">
                <thead>
                    <tr>
                        <th>Model</th><th>PR-AUC</th><th>ROC-AUC</th><th>F1</th>
                        <th>Recall</th><th>Precision</th><th>Event Recall</th><th>Lead Time</th>
                    </tr>
                </thead>
                <tbody>{"".join(summary_rows)}</tbody>
            </table>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
if not holdout_df.empty:
    holdout_rows = []
    for _, r in holdout_df.iterrows():
        proto_label = str(r["protocol"]).replace("80_dev_20_unseen_machines_test", "80 Dev / 20 Unseen Machines").replace("_", " ")
        holdout_rows.append(
            f"<tr>"
            f"<td><strong>{proto_label}</strong></td>"
            f"<td>{float(r['pr_auc']):.3f}</td>"
            f"<td>{float(r['roc_auc']):.3f}</td>"
            f"<td>{float(r['f1']):.3f}</td>"
            f"<td>{float(r['recall']):.3f}</td>"
            f"<td>{float(r['precision']):.3f}</td>"
            f"<td>{float(r['event_recall']):.2f}</td>"
            f"<td>{float(r['mean_lead_time_hours']):.1f}h</td>"
            f"</tr>"
        )
    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-title">Separate 20-Machine Unseen Holdout</div>
            <div class="table-wrap">
                <table class="styled-table">
                    <thead>
                        <tr>
                            <th>Protocol</th><th>PR-AUC</th><th>ROC-AUC</th><th>F1</th>
                            <th>Recall</th><th>Precision</th><th>Event Recall</th><th>Lead Time</th>
                        </tr>
                    </thead>
                    <tbody>{"".join(holdout_rows)}</tbody>
                </table>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

best_row = test_df.loc[test_df["pr_auc"].idxmax()]
holdout_note = (
    f" and holds {float(holdout_df.iloc[0]['pr_auc']):.3f} PR-AUC on 20 unseen machines"
    if not holdout_df.empty
    else ""
)
st.markdown(
    f"""
    <div class="panel-card">
        <div class="panel-title">Interpretation Notes</div>
        <div class="priority-row"><div><span class="priority-num">1</span>{best_row['model']} leads on the temporal test split (PR-AUC {float(best_row['pr_auc']):.3f}, F1 {float(best_row['f1']):.3f}){holdout_note}.</div></div>
        <div class="priority-row"><div><span class="priority-num">2</span>PR-AUC (Average Precision) is the primary metric under ~1.9% positive prevalence — it is not accuracy.</div></div>
        <div class="priority-row"><div><span class="priority-num">3</span>Event Recall of {float(best_row['event_recall']):.2f} reflects at least one alert in the 24h warning window before each eligible failure event.</div></div>
        <div class="kpi-sub" style="margin-top: 10px;">Synthetic Kaggle dataset; no external industrial validation is claimed.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if SHAP_PATH.is_file():
    with st.expander("Global SHAP Feature Influence (300-Row Balanced Test Sample)", expanded=False):
        st.image(str(SHAP_PATH), width="stretch")
