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
