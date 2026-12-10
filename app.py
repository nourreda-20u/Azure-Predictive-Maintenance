import streamlit as st

from dashboard.charts import (
    plot_alert_trend,
    plot_fleet_status_donut,
    plot_risk_distribution,
)
from dashboard.components import (
    init_page,
    render_kpi_cards,
    render_page_header,
    render_sidebar_context,
    status_pill_html,
    sync_session_defaults,
)
from dashboard.config import COLORS, HISTORY_WINDOWS
from dashboard.data_service import (
    compute_alert_trend,
    compute_snapshot_kpis,
    load_dashboard_data,
    rank_inspection_queue,
)

init_page("Executive Overview — Azure Predictive Maintenance")
df, meta = load_dashboard_data()
timestamps, _ = sync_session_defaults(df)
render_sidebar_context(meta, df)

render_page_header(
    "Executive Overview",
    "Fleet health, 24-hour failure risk, and maintenance inspection priorities across the historical sample.",
)

c_ts, c_win, c_meta = st.columns([2.2, 1.1, 1.1])
selected_ts = c_ts.select_slider(
    "Select Timestamp",
    options=timestamps,
    value=st.session_state["selected_ts"],
    format_func=lambda t: t.strftime("%Y-%m-%d %H:%M"),
)
st.session_state["selected_ts"] = selected_ts
window_label = c_win.selectbox("History Window", list(HISTORY_WINDOWS.keys()), index=0)
window_hours = HISTORY_WINDOWS[window_label]
c_meta.text_input("Frozen Threshold / Horizon", value=f"{meta['threshold']:.4f}  |  {meta['horizon_hours']}h", disabled=True)

snapshot = df[df["prediction_time"] == selected_ts].copy()
kpis = compute_snapshot_kpis(snapshot, meta["horizon_hours"])
thr = float(meta["threshold"])
watchlist_low = max(0.0, thr - 0.20)
watchlist_count = int(((snapshot["risk_score"] >= watchlist_low) & (snapshot["risk_score"] < thr)).sum())
below_pct = f"{100.0 * kpis['below'] / kpis['observed']:.1f}%" if kpis["observed"] > 0 else "N/A"

render_kpi_cards(
    [
        {"label": "Sampled Machines", "value": str(kpis["observed"]), "sub": "Observed at selected hour", "icon": "≡"},
        {"label": "Machines Above Threshold", "value": str(kpis["above"]), "sub": f"{kpis['alert_rate_str']} of sampled fleet", "icon": "!", "color": COLORS["alert"], "icon_bg": COLORS["alert_bg"], "icon_color": COLORS["alert"]},
        {"label": "Machines Below Threshold", "value": str(kpis["below"]), "sub": f"{below_pct} (not a safety guarantee)", "icon": "✓", "color": COLORS["below"], "icon_bg": COLORS["below_bg"], "icon_color": COLORS["below"]},
        {"label": "Highest Risk Score", "value": kpis["highest_score_str"], "sub": f"Machine {kpis['highest_machine']}", "icon": "▲", "color": COLORS["primary"]},
    ]
)

m1, m2 = st.columns([1.35, 1.0])
m1.plotly_chart(plot_risk_distribution(snapshot, thr), width="stretch", config={"displayModeBar": False})
m2.plotly_chart(plot_fleet_status_donut(kpis["above"], kpis["below"]), width="stretch", config={"displayModeBar": False})

t1, t2 = st.columns([1.2, 1.0])
with t1:
    ranked = rank_inspection_queue(snapshot, alerts_only=False)
    top5 = ranked.head(5)
    rows_html = "".join(
        f"<tr><td>{int(r['rank'])}</td><td><strong>M-{int(r['machineID'])}</strong></td>"
        f"<td>{float(r['risk_score']):.3f}</td><td>{status_pill_html(r['status'])}</td></tr>"
        for _, r in top5.iterrows()
    )
    st.markdown(
        f"""
        <div class="panel-card" style="min-height: 290px;">
            <div class="panel-title">Top 5 Machines by Risk Score</div>
            <div class="table-wrap">
                <table class="styled-table">
                    <thead><tr><th>#</th><th>Machine ID</th><th>Risk Score</th><th>Status</th></tr></thead>
                    <tbody>{rows_html}</tbody>
                </table>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with t2:
    above_lbl = f"{kpis['above']} Machine" if kpis["above"] == 1 else f"{kpis['above']} Machines"
    watch_lbl = f"{watchlist_count} Machine" if watchlist_count == 1 else f"{watchlist_count} Machines"
    st.markdown(
        f"""
        <div class="panel-card" style="min-height: 290px;">
            <div class="panel-title">Maintenance Inspection Priorities</div>
            <div class="priority-row">
                <div><span class="priority-num">1</span>Inspect machines above threshold (&ge; {thr:.3f})</div>
                <span class="pill-alert">{above_lbl}</span>
            </div>
            <div class="priority-row">
                <div><span class="priority-num">2</span>Review watchlist near threshold ({watchlist_low:.2f}–{thr:.2f})</div>
                <span class="pill-watch">{watch_lbl}</span>
            </div>
            <div class="priority-row">
                <div><span class="priority-num">3</span>Check recent increases in risk score</div>
                <span class="kpi-sub">Machine Details</span>
            </div>
            <div class="priority-row">
                <div><span class="priority-num">4</span>Review maintenance history and sensor readings</div>
                <span class="kpi-sub">Context only</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

trend_df = compute_alert_trend(df, selected_ts, window_hours=window_hours)
st.plotly_chart(plot_alert_trend(trend_df, as_rate=True), width="stretch", config={"displayModeBar": False})
