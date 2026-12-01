"""A played day that ends an arc names the line, in the shop's voice, its chapter skip ends on; no other day names one."""
from tests.content_contract.build import Data, content, data, line, listing


def arc(skip_line: str | None, ends_arc: bool = True, speaker: str = "shop") -> Data:
    d = data()
    d["lines"].append(line("quiet", speaker, "Nobody knocks."))
    d["days"]["played"][0]["ends_arc"] = ends_arc
    if skip_line is not None:
        d["days"]["played"][0]["skip_line"] = skip_line
    return d


def test_an_arc_end_naming_a_shop_line_is_sound_and_the_line_counts_as_said() -> None:
    assert listing(arc("quiet")) == []
    assert content(arc("quiet")).days.played[0].skip_line == "quiet"
    assert ("lines[8]", "unused_line", ()) in listing(arc(None, ends_arc=False))


def test_an_arc_end_with_no_skip_line_is_missing_one() -> None:
    d = arc(None)
    d["lines"].pop()
    assert content(d).days.played[0].skip_line is None
    assert listing(d) == [("days.played[0]", "missing_skip_line", ())]


def test_a_skip_line_on_a_day_that_ends_no_arc_is_refused() -> None:
    assert listing(arc("quiet", ends_arc=False)) == [("days.played[0].skip_line", "skip_line_without_ends_arc", ())]


def test_a_skip_line_naming_no_line_is_an_unknown_id() -> None:
    d = arc("nowhere")
    d["lines"].pop()
    assert listing(d) == [("days.played[0].skip_line", "unknown_id", ())]


def test_a_skip_line_a_villager_speaks_is_the_wrong_speaker() -> None:
    assert listing(arc("quiet", speaker="ann")) == [("days.played[0]:quiet", "wrong_speaker", ())]
