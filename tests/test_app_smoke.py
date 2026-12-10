import sys
from pathlib import Path

import pytest

streamlit_testing = pytest.importorskip("streamlit.testing.v1")
AppTest = streamlit_testing.AppTest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ENTRYPOINTS = (
    "app.py",
    "pages/1_Fleet_Overview.py",
    "pages/2_Machine_Details.py",
    "pages/3_Model_Performance.py",
    "pages/4_Maintenance_Alerts.py",
    "pages/5_About.py",
)


@pytest.mark.parametrize("entrypoint", ENTRYPOINTS)
def test_streamlit_entrypoint_renders_without_exceptions(entrypoint):
    main_app = ROOT / "app.py"
    assert main_app.is_file(), f"Missing Streamlit entrypoint: {main_app}"
    if entrypoint != "app.py":
        assert (ROOT / entrypoint).is_file(), f"Missing Streamlit page: {entrypoint}"

    app = AppTest.from_file(str(main_app), default_timeout=30).run()
    if entrypoint != "app.py":
        app.switch_page(entrypoint).run()

    assert not app.exception, f"{entrypoint} raised a Streamlit exception: {app.exception}"


def _all_markdown_text(app) -> str:
    return "\n".join(m.value for m in app.markdown)


def _sample_alert_and_quiet_timestamps():
    from dashboard.data_service import load_dashboard_data

    df, _ = load_dashboard_data()
    counts = df.groupby("prediction_time")["alert"].sum()
    alert_ts = counts[counts > 0].index[-1]
    quiet_ts = counts[counts == 0].index[0]
    return df, alert_ts, quiet_ts


def test_executive_overview_timestamp_reactivity():
    df, alert_ts, quiet_ts = _sample_alert_and_quiet_timestamps()
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception

    app.session_state["selected_ts"] = alert_ts
    app.run()
    assert not app.exception
    md_alert = _all_markdown_text(app)
    expected_alert_max = f"{float(df.loc[df['prediction_time'] == alert_ts, 'risk_score'].max()):.2f}"
    assert expected_alert_max in md_alert

    app.session_state["selected_ts"] = quiet_ts
    app.run()
    assert not app.exception
    md_quiet = _all_markdown_text(app)
    expected_quiet_max = f"{float(df.loc[df['prediction_time'] == quiet_ts, 'risk_score'].max()):.2f}"
    assert expected_quiet_max in md_quiet
    assert md_alert != md_quiet


def test_fleet_monitoring_filters_reactivity():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/1_Fleet_Overview.py").run()
    assert not app.exception

    initial_rows = len(app.dataframe[0].value)
    assert initial_rows > 1

    first_machine = int(app.dataframe[0].value["machineID"].iloc[0])
    app.text_input[0].set_value(str(first_machine)).run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 1
    assert int(app.dataframe[0].value["machineID"].iloc[0]) == first_machine

    app.text_input[0].set_value("").run()
    app.selectbox[0].select("Alert").run()
    assert not app.exception
    if len(app.dataframe) > 0:
        assert (app.dataframe[0].value["status"] == "Alert").all()


def test_machine_diagnostics_controls_reactivity():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/2_Machine_Details.py").run()
    assert not app.exception

    second_label = app.selectbox[0].options[1]
    second_id = int(second_label.replace("M-", ""))
    app.selectbox[0].select(second_id).run()
    assert not app.exception
    assert second_label in _all_markdown_text(app)

    app.selectbox[1].select("Last 24 hours").run()
    assert not app.exception
    md_24h = _all_markdown_text(app)

    app.selectbox[1].select("Full sample window").run()
    assert not app.exception
    md_full = _all_markdown_text(app)

    assert md_24h != md_full, "Machine Diagnostics did not update when changing Time Range"


def test_model_performance_protocol_and_model_reactivity():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/3_Model_Performance.py").run()
    assert not app.exception

    md_rf = _all_markdown_text(app)
    assert "0.985" in md_rf

    app.selectbox[1].select("Decision Tree").run()
    assert not app.exception
    md_dt = _all_markdown_text(app)
    assert "0.968" in md_dt

    app.selectbox[1].select("SVM").run()
    assert not app.exception
    md_svm = _all_markdown_text(app)
    assert "0.896" in md_svm

    app.selectbox[0].select("Unseen-Machine Holdout (80 Dev / 20 Held-Out)").run()
    assert not app.exception
    md_holdout = _all_markdown_text(app)
    assert "0.977" in md_holdout


def test_maintenance_alerts_timestamp_reactivity():
    _, alert_ts, quiet_ts = _sample_alert_and_quiet_timestamps()
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/4_Maintenance_Alerts.py").run()
    assert not app.exception

    app.session_state["selected_ts"] = alert_ts
    app.run()
    assert not app.exception
    assert len(app.dataframe) == 1
    assert len(app.dataframe[0].value) >= 1

    app.session_state["selected_ts"] = quiet_ts
    app.run()
    assert not app.exception
    assert len(app.dataframe) == 0


def test_about_page_displays_actual_feature_count():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/5_About.py").run()
    assert not app.exception
    assert "39 point-in-time signals" in _all_markdown_text(app)
