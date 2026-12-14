"""End-to-end smoke tests using Streamlit's own AppTest harness."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def _run_app() -> AppTest:
    app = AppTest.from_file(str(APP_PATH), default_timeout=180)
    app.run()
    return app


def _markdown_text(app: AppTest) -> str:
    return "\n".join(block.value for block in app.markdown)


def test_app_renders_without_exceptions():
    app = _run_app()

    assert not app.exception
    assert not app.error
    assert [box.label for box in app.selectbox] == ["Season", "Batter", "Bowler"]
    assert app.selectbox[0].value == 2025
    assert len(app.get("plotly_chart")) == 4

    text = _markdown_text(app)
    for expected in ["Mumbai Indians", "Rohit Sharma", "Hardik Pandya", "445", "726"]:
        assert expected in text
    assert "Computed locally from the provided CSV datasets" in text


def test_all_seasons_selection_updates_kpis_and_dropdowns():
    app = _run_app()
    app.selectbox[0].select_index(0).run()

    assert not app.exception
    # "All Seasons" is None internally and rendered through format_func.
    assert app.selectbox[0].value is None
    assert len(app.get("plotly_chart")) == 4

    text = _markdown_text(app)
    for expected in [
        "Kolkata Knight Riders",
        "Virat Kohli",
        "Harbhajan Singh",
        "5,804",
        "11,120",
    ]:
        assert expected in text
