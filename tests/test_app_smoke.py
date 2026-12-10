from pathlib import Path

import pytest

streamlit_testing = pytest.importorskip("streamlit.testing.v1")
AppTest = streamlit_testing.AppTest

ROOT = Path(__file__).resolve().parents[1]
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
