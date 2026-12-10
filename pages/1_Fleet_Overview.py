import streamlit as st

from dashboard.charts import (
    plot_fleet_status_donut,
    plot_risk_ranking_bar,
    plot_score_heatmap,
)
from dashboard.components import (
    download_csv_button,
    init_page,
    render_kpi_cards,
    render_page_header,
    render_sidebar_context,
    sync_session_defaults,
)
from dashboard.config import COLORS, HISTORY_WINDOWS
from dashboard.data_service import filter_fleet_snapshot, load_dashboard_data

init_page("Fleet Monitoring — Azure Predictive Maintenance")
df, meta = load_dashboard_data()
timestamps, _ = sync_session_defaults(df)
render_sidebar_context(meta, df)

render_page_header(
    "Fleet Monitoring",
    "Compare machine risk scores, alert clusters, and operating telemetry across the 100-machine fleet.",
)

r_ts, r_win = st.columns([2.2, 1.0])
selected_ts = r_ts.select_slider(
    "Observation Timestamp",
    options=timestamps,
    value=st.session_state["selected_ts"],
    format_func=lambda t: t.strftime("%Y-%m-%d %H:%M"),
)
st.session_state["selected_ts"] = selected_ts
window_label = r_win.selectbox("Heatmap Window", list(HISTORY_WINDOWS.keys()), index=0)

f2, f3, f4 = st.columns([1.2, 1.0, 1.0])
machine_query = f2.text_input("Machine Search", placeholder="e.g. 18 or M-18")
status_filter = f3.selectbox("Alert Status", ["All", "Alert", "Below threshold"])
sort_by = f4.selectbox("Sort By", ["Highest risk", "Lowest risk", "Machine ID"])

snapshot = df[df["prediction_time"] == selected_ts].copy()
filtered = filter_fleet_snapshot(snapshot, machine_query=machine_query, status_filter=status_filter, sort_by=sort_by)

thr = float(meta["threshold"])
watchlist_low = max(0.0, thr - 0.20)
active_alerts = int((filtered["alert"] == 1).sum()) if not filtered.empty else 0
watchlist_n = int(((filtered["risk_score"] >= watchlist_low) & (filtered["risk_score"] < thr)).sum()) if not filtered.empty else 0
avg_risk = f"{float(filtered['risk_score'].mean()):.2f}" if not filtered.empty else "N/A"

render_kpi_cards(
    [
        {"label": "Machines in View", "value": str(len(filtered)), "sub": f"Out of {len(snapshot)} observed", "icon": "≡"},
        {"label": "Active Alerts", "value": str(active_alerts), "sub": f"Score >= {thr:.3f}", "icon": "!", "color": COLORS["alert"], "icon_bg": COLORS["alert_bg"], "icon_color": COLORS["alert"]},
        {"label": "Watchlist Machines", "value": str(watchlist_n), "sub": f"Score {watchlist_low:.2f}–{thr:.2f}", "icon": "⚑", "color": COLORS["warning"], "icon_bg": COLORS["warning_bg"], "icon_color": COLORS["warning"]},
        {"label": "Average Risk Score", "value": avg_risk, "sub": "Across filtered fleet", "icon": "∿", "color": COLORS["primary"]},
    ]
)

if filtered.empty:
    st.warning("No observations match the selected filters at this timestamp.")
else:
    c1, c2 = st.columns([1.05, 1.35])
    c1.plotly_chart(plot_risk_ranking_bar(filtered, thr), width="stretch", config={"displayModeBar": False})
    heatmap_df = df[df["machineID"].isin(filtered["machineID"])]
    c2.plotly_chart(
        plot_score_heatmap(heatmap_df, selected_ts, window_hours=HISTORY_WINDOWS[window_label]),
        width="stretch",
        config={"displayModeBar": False},
    )

    s_left, s_right = st.columns([1.0, 1.15])
    s_left.plotly_chart(
        plot_fleet_status_donut(active_alerts, len(filtered) - active_alerts, watchlist=watchlist_n),
        width="stretch",
        config={"displayModeBar": False},
    )
    with s_right:
        st.markdown(
            f"""
            <div class="panel-card" style="min-height: 300px;">
                <div class="panel-title">Filtering Summary</div>
                <div class="priority-row"><span>Timestamp</span><strong>{selected_ts.strftime('%Y-%m-%d %H:%M')}</strong></div>
                <div class="priority-row"><span>Frozen Threshold</span><strong>{thr:.4f}</strong></div>
                <div class="priority-row"><span>Status Filter</span><strong>{status_filter}</strong></div>
                <div class="priority-row"><span>Machine Query</span><strong>{machine_query or 'All'}</strong></div>
                <div class="priority-row"><span>Rows Shown</span><strong>{len(filtered)} / {len(snapshot)}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Machine Risk Table")
    display_cols = [
        "rank",
        "machineID",
        "prediction_time",
        "risk_score",
        "status",
        "volt",
        "rotate",
        "pressure",
        "vibration",
    ]
    st.dataframe(
        filtered[display_cols],
        width="stretch",
        hide_index=True,
        column_config={
            "rank": st.column_config.NumberColumn("#", format="%d"),
            "machineID": st.column_config.NumberColumn("Machine ID", format="M-%d"),
            "prediction_time": st.column_config.DatetimeColumn("Timestamp", format="YYYY-MM-DD HH:mm"),
            "risk_score": st.column_config.ProgressColumn("Risk Score", min_value=0.0, max_value=1.0, format="%.3f"),
            "status": "Status",
            "volt": st.column_config.NumberColumn("Voltage", format="%.1f"),
            "rotate": st.column_config.NumberColumn("Rotation", format="%.1f"),
            "pressure": st.column_config.NumberColumn("Pressure", format="%.1f"),
            "vibration": st.column_config.NumberColumn("Vibration", format="%.1f"),
        },
    )
    download_csv_button(
        filtered[display_cols],
        filename=f"fleet_snapshot_{selected_ts.strftime('%Y%m%d_%H%M')}.csv",
        label="Download Filtered CSV",
    )
