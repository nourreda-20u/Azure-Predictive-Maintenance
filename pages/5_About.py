import pandas as pd
import streamlit as st

from dashboard.components import init_page, render_page_header, render_sidebar_context
from dashboard.data_service import load_dashboard_data

init_page("About Project — Azure Predictive Maintenance")
df, meta = load_dashboard_data()
render_sidebar_context(meta, df)

render_page_header(
    "About Azure Predictive Maintenance",
    "Project overview, predictive maintenance methodology, architecture, and team contributions.",
)

c1, c2 = st.columns([1.3, 1.0])
with c1:
    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">What is Predictive Maintenance?</div>
            <p>Predictive Maintenance (PdM) uses historical sensor telemetry, error logs, and component service history to identify equipment at elevated risk of failure before a breakdown occurs.</p>
            <p>In this project, we frame the problem as a <strong>24-hour any-component failure risk classification task</strong> over <code>(T, T + 24h]</code> using the synthetic Microsoft Azure Predictive Maintenance dataset (100 machines, 876,100 hourly records).</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">Project Objectives</div>
            <div class="priority-row"><div><span class="priority-num">1</span>Validate source keys, hourly coverage, and referential integrity in SQL Server.</div></div>
            <div class="priority-row"><div><span class="priority-num">2</span>Build strictly point-in-time rolling sensor, error, and maintenance features with zero future leakage.</div></div>
            <div class="priority-row"><div><span class="priority-num">3</span>Compare Dummy, Decision Tree, Random Forest, and SVM models on identical chronological splits with a 24-hour purge gap.</div></div>
            <div class="priority-row"><div><span class="priority-num">4</span>Evaluate row-level metrics (PR-AUC, F1) and event-level early warning (Event Recall, Lead Time, False Alerts/1k hours).</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">End-to-End Workflow</div>
            <ol style="margin: 6px 0 0 18px; line-height: 1.8;">
                <li><strong>SQL Server:</strong> Schema, bulk load, validation, and <code>vw_pit_features</code>.</li>
                <li><strong>Python Data Contract:</strong> 24h labeling, 70/15/15 chronological split + 24h purge.</li>
                <li><strong>Training &amp; Artifacts:</strong> YAML-driven scikit-learn pipelines saved with metadata JSON.</li>
                <li><strong>Evaluation:</strong> Frozen validation thresholds, untouched test, 80/20 unseen-machine holdout, and SHAP.</li>
                <li><strong>Streamlit Dashboard:</strong> Historical sample replay using the saved Random Forest artifact.</li>
            </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="panel-card">
            <div class="panel-title">Technology Stack</div>
            <span class="pill-blue">SQL Server / T-SQL</span>
            <span class="pill-blue">Python 3.12</span>
            <span class="pill-blue">Pandas &amp; NumPy</span>
            <span class="pill-blue">Scikit-learn</span>
            <span class="pill-blue">SHAP</span>
            <span class="pill-blue">Streamlit &amp; Plotly</span>
            <span class="pill-blue">Pytest &amp; Ruff CI</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.subheader("Project Team (DEPI × AMIT Learning)")
team_df = pd.DataFrame(
    [
        {"Member": "Mohamed Ahmed Mostafa", "Role": "Data Engineering & SQL Server"},
        {"Member": "Abdelaziz Eid Abdelaziz", "Role": "EDA & Data Preprocessing"},
        {"Member": "Hamza Mostafa Ali", "Role": "Decision Tree & Random Forest"},
        {"Member": "Nour Reda Ramadan", "Role": "SVM, Model Evaluation & V2 Dashboard"},
    ]
)
st.dataframe(team_df, use_container_width=True, hide_index=True)

st.info(
    "Scope & Limitations: The dataset is synthetic (Kaggle Azure PdM v3). Sensor units and maintenance costs are unspecified, "
    "and this dashboard replays a precomputed historical sample rather than live IoT telemetry."
)
