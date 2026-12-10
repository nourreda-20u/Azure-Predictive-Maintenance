from pathlib import Path

import pytest

streamlit_testing = pytest.importorskip("streamlit.testing.v1")
AppTest = streamlit_testing.AppTest

ENTRYPOINTS = (
    "app.py",
    "pages/1_Fleet_Overview.py",
    "pages/2_Machine_Details.py",
    "pages/3_Model_Performance.py",
)


@pytest.mark.parametrize("entrypoint", ENTRYPOINTS)
def test_streamlit_entrypoint_renders_without_exceptions(entrypoint):
    path = Path(entrypoint)
    assert path.is_file(), f"Missing Streamlit entrypoint: {path}"

    app = AppTest.from_file(str(path), default_timeout=30).run()

    assert not app.exception, f"{entrypoint} raised a Streamlit exception: {app.exception}"
