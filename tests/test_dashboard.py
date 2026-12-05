"""Dashboard smoke tests using Streamlit's AppTest harness."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.mark.integration
def test_dashboard_renders_without_exception(project_root: Path):
    from streamlit.testing.v1 import AppTest

    app = project_root / "dashboard" / "app.py"
    if not app.exists():
        pytest.skip("dashboard not found")
    at = AppTest.from_file(str(app), default_timeout=180).run()
    assert not at.exception
    assert not at.error
    assert at.title[0].value == "AI and the Technology Job Market"
    assert len(at.tabs) == 8
    assert len(at.metric) >= 4


@pytest.mark.integration
def test_dashboard_filters_update(project_root: Path):
    from streamlit.testing.v1 import AppTest

    app = project_root / "dashboard" / "app.py"
    if not app.exists():
        pytest.skip("dashboard not found")
    at = AppTest.from_file(str(app), default_timeout=180).run()
    country_filter = at.sidebar.multiselect[0]
    country_filter.set_value(["US"])
    at.run()
    assert not at.exception
