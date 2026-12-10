import streamlit as st

from dashboard.charts import plot_alert_trend
from dashboard.components import (
    download_csv_button,
    init_page,
    render_kpi_cards,
    render_sidebar_context,
    sync_session_defaults,
)
from dashboard.config import COLORS, HISTORY_WINDOWS
from dashboard.data_service import (
    compute_alert_trend,
    compute_snapshot_kpis,
    load_dashboard_data,
    rank_inspection_queue,
)

init_page("Maintenance Alert Center — Azure PdM")
df, meta = load_dashboard_data()
timestamps, _ = sync_session_defaults(df)
render_sidebar_context(meta, df)

st.title("04 / Maintenance Alert Center")
st.caption("Prioritize equipment above the frozen threshold at the selected historical observation hour.")

c1, c2, c3, c4 = st.columns([2.2, 1.2, 1.1, 1.1])
selected_ts = c1.select_slider(
    "Observation timestamp",
    options=timestamps,
    value=st.session_state["selected_ts"],
    format_func=lambda t: t.strftime("%Y-%m-%d %H:%M"),
)
st.session_state["selected_ts"] = selected_ts
machine_query = c2.text_input("Machine search", placeholder="All machines")
order_by = c3.selectbox("Order", ["Highest risk first", "Machine ID"])
window_label = c4.selectbox("History window", list(HISTORY_WINDOWS.keys()), index=0)

snapshot = df[df["prediction_time"] == selected_ts].copy()
kpis = compute_snapshot_kpis(snapshot, meta["horizon_hours"])

render_kpi_cards(
    [
        {"label": "Flagged machines", "value": str(kpis["above"]), "sub": "At selected hour", "color": COLORS["alert"]},
        {"label": "Highest score", "value": kpis["highest_score_str"], "sub": kpis["highest_machine"], "color": COLORS["primary"]},
        {"label": "Prediction horizon", "value": f"{kpis['horizon_hours']}h", "sub": "Model metadata"},
        {"label": "Frozen threshold", "value": f"{meta['threshold']:.3f}", "sub": "Unchanged from validation"},
    ]
)

queue = rank_inspection_queue(snapshot, alerts_only=True)
query = machine_query.strip().lower().replace("m-", "")
if query and not queue.empty:
    queue = queue[queue["machineID"].astype(str).str.contains(query, case=False, na=False)]
if order_by == "Machine ID" and not queue.empty:
    queue = queue.sort_values("machineID", ascending=True).reset_index(drop=True)

st.subheader("Inspection Queue (Above Frozen Threshold)")
if queue.empty:
    st.info("No sampled machines exceed the frozen threshold for the current timestamp and filter.")
else:
    export_cols = ["rank", "machineID", "prediction_time", "risk_score", "status", "suggested_action"]
    st.dataframe(queue[export_cols], use_container_width=True, hide_index=True)
    download_csv_button(
        queue[export_cols],
        filename=f"inspection_queue_{selected_ts.strftime('%Y%m%d_%H%M')}.csv",
        label="Export queue CSV",
    )

left, right = st.columns([1.5, 1])
trend_df = compute_alert_trend(df, selected_ts, window_hours=HISTORY_WINDOWS[window_label])
left.plotly_chart(plot_alert_trend(trend_df), use_container_width=True)

with right:
    st.subheader("Inspection Guidance")
    st.markdown(
        """
        <div class="guidance-box">
            <strong>Suggested workflow (generic guidance, not automatic work orders):</strong><br><br>
            01. Review latest sensor readings and 24-hour trends in Machine Diagnostics.<br>
            02. Check recent error counts and hours since component maintenance.<br>
            03. Prioritize inspection according to operational policy.<br><br>
            <small>No confirmed failures, component diagnoses, or cost savings are implied.</small>
        </div>
        """,
        unsafe_allow_html=True,
    )
