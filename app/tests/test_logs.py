import logging

import pytest

from gotobeds_app import logs


def test_one_logfmt_line_per_event_and_an_exception_without_its_message(capsys: pytest.CaptureFixture[str]):
    logs.setup({"LOG_LEVEL": "info"})
    log = logging.getLogger("gotobeds.test")
    logs.info(log, "app.start", build="abc", note="two words", empty="", gone=None)
    try:
        raise ValueError("player typed this")
    except ValueError:
        logs.error(log, "app.failed", count=2)
    first, second = capsys.readouterr().out.splitlines()
    assert first.endswith('level=info logger=gotobeds.test event=app.start build=abc note="two words" empty=""')
    assert "event=app.failed count=2 exc=ValueError tb=" in second
    assert "player typed this" not in second


def test_values_cannot_forge_a_field_or_a_line():
    assert logs.value('a" b=c\nd') == '"a\\" b=c\\nd"'
    assert logs.value(True) == "true" and logs.value(1.234) == "1.23"


def _descend_through_the_handler(depth: int) -> None:
    if depth:
        _descend_through_the_handler(depth - 1)
    raise ValueError("deep")


@pytest.mark.xfail(strict=True, reason="#1018: the value cap cuts the tb from its inner end")
def test_a_deep_traceback_keeps_the_raising_frame_and_drops_the_outer_ones(capsys: pytest.CaptureFixture[str]):
    logs.setup({"LOG_LEVEL": "info"})
    try:
        _descend_through_the_handler(30)
    except ValueError:
        logs.error(logging.getLogger("gotobeds.test"), "app.failed")
    line = capsys.readouterr().out.strip()
    tb = line.split(" tb=", 1)[1]
    assert tb.endswith(":_descend_through_the_handler") and "test_logs.py" in tb.rsplit(">", 1)[-1]
    assert len(tb) <= 302 and not tb.endswith("...")
