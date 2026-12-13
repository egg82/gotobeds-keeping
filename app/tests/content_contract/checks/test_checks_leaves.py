"""A visit's `leaves` (its exit line by how it ended) and a scene's `leaves` (the cast's exit): parsed, heard through the
entry, and checked like any other line reference."""
from tests.content_contract.build import Data, content, data, line, listing, put, span
from tests.content_contract.test_format import refused


def with_exits() -> Data:
    d = data()
    d["lines"] += [line("ann_out", "shop", "Ann goes."), line("dusk_out", "shop", "They go.")]
    put(d, ("visits", 0, "leaves"), {"served": "ann_out", "left": "ann_out"})
    put(d, ("scenes", 0, "leaves"), "dusk_out")
    return d


def test_exits_parse_by_how_the_visit_ended_and_are_heard() -> None:
    c = content(with_exits())
    assert dict(c.visits[0].leaves) == {"served": "ann_out", "left": "ann_out"} and "ann_out" in c.visits[0].lines
    assert c.scenes[0].leaves == "dusk_out" and dict(c.visits[1].leaves) == {} and c.scenes[0].lines == ("scene_line", "shop_says")
    assert listing(with_exits()) == []


def test_an_unknown_ending_or_an_empty_set_is_refused() -> None:
    error = refused(put(with_exits(), ("visits", 0, "leaves"), {"vanished": "ann_out"}))
    assert (error.where, error.reason) == ("visits[0].leaves.vanished", "bad_value")
    assert refused(put(with_exits(), ("visits", 0, "leaves"), {})).where == "visits[0].leaves"


def test_an_exit_naming_no_line_is_unknown() -> None:
    d = put(put(with_exits(), ("visits", 0, "leaves", "left"), "nope"), ("scenes", 0, "leaves"), "gone")
    found = [(w, r) for w, r, _ in listing(d)]
    assert ("visits[0].leaves.left", "unknown_id") in found and ("scenes[0].leaves", "unknown_id") in found


def door(ident: str) -> Data:
    return line(ident, "shop", spans=[span("Off they go, "), span("and the door shuts", cue="door"), span(".")])


def back_door(ident: str) -> Data:
    return line(ident, "shop", spans=[span("Off they go, "), span("and the back door shuts", cue="back_door"), span(".")])


def with_rule() -> Data:
    """`with_exits()` with the rule switched on: shared exits for every ending but a trade, each exit with the door, and
    each named villager's visit with an exit of its own for every ending it can reach."""
    d = with_exits()
    d["lines"] = [x for x in d["lines"] if x["id"] not in ("ann_out", "dusk_out")]
    d["lines"] += [door("ann_out"), door("dusk_out"), door("all_out"), door("bo_out")]
    d["exits"] = {k: ["all_out"] for k in ("served", "owed", "promised", "left", "declined")}
    put(d, ("visits", 0, "leaves", "declined"), "ann_out")
    put(d, ("visits", 1, "leaves"), {"traded": "bo_out", "left": "bo_out"})
    return d


def found(d: Data) -> list[tuple[str, str]]:
    return [(w, r) for w, r, _ in listing(d)]


def test_with_the_rule_on_the_sound_set_has_no_problems() -> None:
    assert listing(with_rule()) == [] and dict(content(with_rule()).exits or {})["left"] == ("all_out",)


def test_each_exit_check_goes_red_on_a_planted_fault() -> None:
    d = with_rule()
    del d["exits"]["declined"]
    assert ("exits.declined", "missing_shared_exit") in found(d)
    assert ("visits[0].leaves.traded", "unreachable_exit") in found(put(with_rule(), ("visits", 0, "leaves", "traded"), "ann_out"))
    assert ("visits[1].leaves.traded", "no_exit") in found(put(with_rule(), ("visits", 1, "leaves"), {"left": "bo_out"}))
    plain = with_rule()
    plain["lines"] = [x if x["id"] != "all_out" else line("all_out", "shop", "Gone.") for x in plain["lines"]]
    assert [r for _, r in found(plain) if r == "exit_without_door"] == ["exit_without_door"]
    assert ("exits.left[0]", "unknown_id") in found(put(with_rule(), ("exits", "left"), ["nope"]))


def test_an_exit_at_the_back_step_carries_the_back_door_cue_instead() -> None:
    d = with_rule()
    d["lines"] = [x for x in d["lines"] if x["id"] != "all_out"] + [back_door("all_out")]
    assert found(d) == [], "an exit cued back_door satisfies the rule"
    d["lines"] = [x if x["id"] != "all_out" else line("all_out", "shop", "Gone.") for x in d["lines"]]
    assert [r for _, r in found(d)] == ["exit_without_door"], "control: an exit with no cue still fails"


def held() -> Data:
    """Bo's settling trade wants the balm the shop starts with, and nothing else takes balm."""
    return put(put(with_rule(), ("remedies", 0, "on_hand"), 1), ("visits", 1, "settles"), True)


def test_a_settling_trade_for_a_remedy_sure_to_be_in_stock_can_only_end_traded_so_it_may_have_no_left_exit() -> None:
    assert found(put(held(), ("visits", 1, "leaves"), {"traded": "bo_out"})) == []
    assert found(held()) == [("visits[1].leaves.left", "unreachable_exit")]
    assert found(put(with_rule(), ("visits", 1, "leaves"), {"traded": "bo_out"})) == [("visits[1].leaves.left", "missing_own_exit")]


def visits(d: Data) -> list[tuple[str, str]]:
    """The problems at a visit (a bare sourcing leaves the fern's other supplies unsourced)."""
    return [p for p in found(d) if p[0].startswith("visits")]


def test_a_remedy_the_shop_starts_with_but_can_spend_first_is_not_sure_so_the_left_exit_is_needed() -> None:
    bed = {"id": "bed", "name": "Bed", "from": {"kind": "herb_bed"}, "hours": 1, "brings": {"fern": 1}, "wants": ["balm"],
           "source": "draft"}
    spent = put(put(held(), ("sourcing",), [bed]), ("visits", 1, "leaves"), {"traded": "bo_out"})
    assert visits(spent) == [("visits[1].leaves.left", "missing_own_exit")], "the bed takes balm the afternoon Bo comes"
    morning = put(put(spent, ("days", "played", 0, "afternoon"), []), ("days", "played", 0, "morning"), ["ann_visit", "bo_visit"])
    assert visits(morning) == [], "control: Bo comes the morning before the bed can take it"


def test_a_settling_trade_for_a_remedy_the_shop_may_not_hold_can_end_left_so_it_needs_its_own_left_exit() -> None:
    settling = put(with_rule(), ("visits", 1, "settles"), True)
    assert found(settling) == [], "nothing to start with: it can settle with none held"
    assert found(put(settling, ("visits", 1, "leaves"), {"traded": "bo_out"})) == [("visits[1].leaves.left", "missing_own_exit")]


def test_a_named_villager_missing_an_exit_of_their_own_is_red_and_anyone_else_takes_a_shared_one() -> None:
    d = with_rule()
    del d["visits"][0]["leaves"]["declined"]
    assert found(d) == [("visits[0].leaves.declined", "missing_own_exit")]
    unnamed = put(put(with_rule(), ("visits", 1, "leaves"), {"traded": "bo_out"}), ("villagers", 1, "role"), "keeper")
    assert found(unnamed) == []


def test_a_missed_exit_is_the_visits_own_needs_no_shared_one_and_is_unreachable_with_no_wrong_reply() -> None:
    d = put(with_rule(), ("visits", 0, "leaves", "missed"), "ann_out")
    assert found(d) == [] and "missed" not in (d["exits"])
    right_only = put(d, ("visits", 0, "on_outcome"), {o: {**r, "meets": "real_problem"} for o, r in d["visits"][0]["on_outcome"].items()})
    assert found(right_only) == [("visits[0].leaves.missed", "unreachable_exit")]
