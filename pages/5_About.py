import streamlit as st

from dashboard.components import init_page, render_page_header, render_sidebar_context
from dashboard.data_service import load_dashboard_data

init_page("About — Azure Predictive Maintenance")
df, meta = load_dashboard_data()
render_sidebar_context(meta, df)

render_page_header(
    "About This Platform",
    "Overview of the Azure Predictive Maintenance web application, its scoring workflow, and analytical scope.",
)

c1, c2 = st.columns([1.25, 1.0])
with c1:
    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">Platform Purpose</div>
            <p><strong>Azure Predictive Maintenance</strong> is a decision-support dashboard for monitoring equipment failure risk across an industrial machine fleet.</p>
            <p>At each hourly observation, the platform scores the probability of an any-component failure occurring within the next <strong>24 hours</strong>, helping reliability teams prioritize inspections before unexpected downtime happens.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">Workspace Modules</div>
            <div class="priority-row"><div><span class="priority-num">1</span><strong>Executive Overview (app)</strong> — Fleet-wide risk summary, status distribution, and top-risk equipment at a glance.</div></div>
            <div class="priority-row"><div><span class="priority-num">2</span><strong>Fleet Overview</strong> — Searchable 100-machine table, Top-15 risk ranking, and 24-hour risk heatmaps.</div></div>
            <div class="priority-row"><div><span class="priority-num">3</span><strong>Machine Details</strong> — Single-machine risk trends, sensor deviations vs 24h mean, error logs, and maintenance recency.</div></div>
            <div class="priority-row"><div><span class="priority-num">4</span><strong>Maintenance Alerts</strong> — Actionable queue of machines exceeding the frozen risk threshold with CSV export.</div></div>
            <div class="priority-row"><div><span class="priority-num">5</span><strong>Model Performance</strong> — Offline validation and test benchmarks comparing all candidate ML models.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-title">Prediction Pipeline</div>
            <div class="priority-row"><span>Active Model</span><strong>Random Forest ({meta['model_version']})</strong></div>
            <div class="priority-row"><span>Prediction Horizon</span><strong>{meta['horizon_hours']} hours</strong></div>
            <div class="priority-row"><span>Frozen Alert Threshold</span><strong>{meta['threshold']:.4f}</strong></div>
            <div class="priority-row"><span>Input Features</span><strong>{len(meta.get('feature_cols', []))} point-in-time signals</strong></div>
            <div class="priority-row"><span>Fleet Size</span><strong>{int(df['machineID'].nunique())} machines (7-day historical replay)</strong></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">Core Technologies</div>
            <span class="pill-blue">Python</span>
            <span class="pill-blue">Scikit-learn</span>
            <span class="pill-blue">Pandas &amp; NumPy</span>
            <span class="pill-blue">Streamlit</span>
            <span class="pill-blue">Plotly</span>
            <span class="pill-blue">SHAP</span>
            <span class="pill-blue">SQL Server</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">Data Scope &amp; Limitations</div>
            <p style="margin: 0; color: #94A3B8; font-size: 0.88rem; line-height: 1.55;">
                This application replays a historical sample derived from the synthetic Microsoft Azure Predictive Maintenance dataset.
                Risk scores are generated offline by the saved model artifact and do not represent live IoT sensor streaming or automated work-order dispatch.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
