import streamlit as st

from dashboard.charts import plot_alert_trend, plot_fleet_status_donut
from dashboard.components import (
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

init_page("Executive Overview — Azure PdM")
df, meta = load_dashboard_data()
timestamps, _ = sync_session_defaults(df)
render_sidebar_context(meta, df)

st.title("Executive Overview")
st.caption("Fleet intelligence / 24-hour failure risk prediction — synthetic historical sample replay.")

c_ts, c_win = st.columns([2, 1])
selected_ts = c_ts.select_slider(
    "Observation timestamp",
    options=timestamps,
    value=st.session_state["selected_ts"],
    format_func=lambda t: t.strftime("%Y-%m-%d %H:%M"),
)
st.session_state["selected_ts"] = selected_ts
window_label = c_win.selectbox("History window", list(HISTORY_WINDOWS.keys()), index=0)
window_hours = HISTORY_WINDOWS[window_label]

snapshot = df[df["prediction_time"] == selected_ts].copy()
kpis = compute_snapshot_kpis(snapshot, meta["horizon_hours"])

render_kpi_cards(
    [
        {"label": "Observed machines", "value": str(kpis["observed"]), "sub": "Historical snapshot"},
        {"label": "Above threshold", "value": str(kpis["above"]), "sub": "Inspection priority", "color": COLORS["alert"]},
        {"label": "Below threshold", "value": str(kpis["below"]), "sub": "Not a safety guarantee", "color": COLORS["below"]},
        {"label": "Alert rate", "value": kpis["alert_rate_str"], "sub": f"{kpis['above']} / {kpis['observed']} observed"},
        {"label": "Highest score", "value": kpis["highest_score_str"], "sub": kpis["highest_machine"], "color": COLORS["primary"]},
        {"label": "Prediction horizon", "value": f"{kpis['horizon_hours']}h", "sub": "Model metadata"},
    ]
)

trend_df = compute_alert_trend(df, selected_ts, window_hours=window_hours)
col_left, col_right = st.columns([1.6, 1])
col_left.plotly_chart(plot_alert_trend(trend_df), use_container_width=True)
col_right.plotly_chart(
    plot_fleet_status_donut(kpis["above"], kpis["below"], meta["threshold"]),
    use_container_width=True,
)

ranked = rank_inspection_queue(snapshot, alerts_only=False)
top5 = ranked.head(5).copy()
top5["machine"] = top5["machineID"].apply(lambda m: f"M-{int(m)}")

q_left, q_right = st.columns([1.4, 1])
with q_left:
    st.subheader("Inspection Priorities (Top 5 at Selected Hour)")
    st.dataframe(
        top5[["rank", "machine", "risk_score", "status", "suggested_action"]],
        use_container_width=True,
        hide_index=True,
    )

with q_right:
    st.subheader("Next Action Guidance")
    flagged = ranked[ranked["alert"] == 1].head(3)
    if flagged.empty:
        guidance = "No sampled machines exceed the frozen alert threshold at this hour. Continue routine monitoring."
    else:
        lines = [
            f"{i}. Inspect **M-{int(r['machineID'])}** (score `{r['risk_score']:.3f}`) — review sensor traces and maintenance history."
            for i, (_, r) in enumerate(flagged.iterrows(), start=1)
        ]
        guidance = "<br>".join(lines)
    st.markdown(
        f'<div class="guidance-box">{guidance}<br><br><small>Risk scores are threshold-based model outputs, not confirmed failures.</small></div>',
        unsafe_allow_html=True,
    )
