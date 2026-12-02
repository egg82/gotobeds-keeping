import pytest

from gotobeds_app.engine.marsh import figure


@pytest.fixture(autouse=True)
def two_workings_a_post(monkeypatch: pytest.MonkeyPatch) -> None:
    """The cases here count in twos, so they hold whatever pace the shipped thresholds are tuned to; the shipped ones are
    read in `test_figure_pace.py`."""
    monkeypatch.setattr(figure, "WORKINGS_TO_POST", tuple(range(2, 16, 2)))
