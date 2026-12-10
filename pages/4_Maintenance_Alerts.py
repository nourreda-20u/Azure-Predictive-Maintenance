import streamlit as st

from dashboard.charts import plot_alert_trend
from dashboard.components import (
    download_csv_button,
    init_page,
    render_kpi_cards,
    render_page_header,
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

init_page("Maintenance Alerts — Azure Predictive Maintenance")
df, meta = load_dashboard_data()
timestamps, _ = sync_session_defaults(df)
render_sidebar_context(meta, df)

render_page_header(
    "Maintenance Alerts",
    "Actionable inspection queue ranked by model risk score above the frozen validation threshold.",
)

c1, c2, c3, c4 = st.columns([2.2, 1.2, 1.1, 1.1])
selected_ts = c1.select_slider(
    "Observation Timestamp",
    options=timestamps,
    value=st.session_state["selected_ts"],
    format_func=lambda t: t.strftime("%Y-%m-%d %H:%M"),
)
st.session_state["selected_ts"] = selected_ts
machine_query = c2.text_input("Machine Search", placeholder="All machines")
order_by = c3.selectbox("Order", ["Highest risk first", "Machine ID"])
window_label = c4.selectbox("History Window", list(HISTORY_WINDOWS.keys()), index=0)

snapshot = df[df["prediction_time"] == selected_ts].copy()
kpis = compute_snapshot_kpis(snapshot, meta["horizon_hours"])
thr = float(meta["threshold"])

render_kpi_cards(
    [
        {"label": "Flagged Machines", "value": str(kpis["above"]), "sub": "At selected timestamp", "icon": "!", "color": COLORS["alert"], "icon_bg": COLORS["alert_bg"], "icon_color": COLORS["alert"]},
        {"label": "Highest Risk Score", "value": kpis["highest_score_str"], "sub": f"Machine {kpis['highest_machine']}", "icon": "▲", "color": COLORS["primary"]},
        {"label": "Prediction Horizon", "value": f"{kpis['horizon_hours']}h", "sub": "Model metadata", "icon": "⏱"},
        {"label": "Frozen Threshold", "value": f"{thr:.3f}", "sub": "Selected on validation", "icon": "—"},
    ]
)

queue = rank_inspection_queue(snapshot, alerts_only=True)
if not queue.empty:
    queue["severity"] = queue["risk_score"].apply(lambda s: "Critical (>= 0.90)" if float(s) >= 0.90 else "High (Above Threshold)")
query = machine_query.strip().lower().replace("m-", "")
if query and not queue.empty:
    queue = queue[queue["machineID"].astype(str).str.contains(query, case=False, na=False)]
if order_by == "Machine ID" and not queue.empty:
    queue = queue.sort_values("machineID", ascending=True).reset_index(drop=True)

st.subheader("Active Inspection Queue (Above Frozen Threshold)")
if queue.empty:
    st.info("No sampled machines exceed the frozen threshold for the current timestamp and filter.")
else:
    export_cols = ["rank", "machineID", "prediction_time", "risk_score", "severity", "status", "suggested_action"]
    st.dataframe(
        queue[export_cols],
        width="stretch",
        hide_index=True,
        column_config={
            "rank": st.column_config.NumberColumn("#", format="%d"),
            "machineID": st.column_config.NumberColumn("Machine ID", format="M-%d"),
            "prediction_time": st.column_config.DatetimeColumn("Timestamp", format="YYYY-MM-DD HH:mm"),
            "risk_score": st.column_config.ProgressColumn("Risk Score", min_value=0.0, max_value=1.0, format="%.3f"),
            "severity": "Severity",
            "status": "Status",
            "suggested_action": "Suggested Action",
        },
    )
    download_csv_button(
        queue[export_cols],
        filename=f"inspection_queue_{selected_ts.strftime('%Y%m%d_%H%M')}.csv",
        label="Export Queue CSV",
    )

left, right = st.columns([1.45, 1.0])
trend_df = compute_alert_trend(df, selected_ts, window_hours=HISTORY_WINDOWS[window_label])
left.plotly_chart(plot_alert_trend(trend_df, as_rate=False), width="stretch", config={"displayModeBar": False})

with right:
    st.markdown(
        """
        <div class="panel-card" style="min-height: 280px;">
            <div class="panel-title">Inspection Guidance</div>
            <div class="priority-row"><div><span class="priority-num">1</span>Review latest sensor readings and 24h trends in Machine Diagnostics.</div></div>
            <div class="priority-row"><div><span class="priority-num">2</span>Check recent 24h error counts and component maintenance recency.</div></div>
            <div class="priority-row"><div><span class="priority-num">3</span>Prioritize equipment according to operational maintenance policy.</div></div>
            <div class="kpi-sub" style="margin-top: 10px;">Generic workflow guidance only — no automatic work orders, confirmed failures, or cost savings are implied.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
