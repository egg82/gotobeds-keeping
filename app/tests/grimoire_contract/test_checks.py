"""The load-time checks on the grimoire (content/grimoire_checks.py)."""
from typing import Any

from gotobeds_app.content import check_grimoire
from gotobeds_app.engine import content_from_data

from tests.grimoire_contract import build as gb


def problems(*entries: dict[str, Any], tags: dict[str, list[str]] | None = None) -> list[tuple[str, str]]:
    data = gb.content_data(list(entries))
    for x in data["ingredients"]:
        x["tags"] = (tags or {}).get(x["id"], ["warming"])
    return [(p.where, p.reason) for p in check_grimoire(content_from_data(data), {}, {})]


def test_sound_entries_have_no_problems() -> None:
    assert problems(gb.entry("a"), gb.entry("g", kind="guess"),
                    gb.entry("b", {"beat": "d_plain", "is": ["cured_a"]}, closes="g"),
                    gb.entry("c", {"trust": "wilf", "is": ["close"]}), gb.entry("d", {"used": "salt"})) == []


def test_an_ingredient_tag_the_grimoire_does_not_list() -> None:
    assert problems(tags={"dew": ["warming", "hollowing"]}) == [("ingredients[1].tags[1]", "unknown_id")]


def test_a_page_about_nobody() -> None:
    assert problems(gb.entry("a", about="nothing")) == [("grimoire.entries[0].about.ingredient", "unknown_id")]


def test_learned_by_use_needs_an_ingredient_some_recipe_uses_up() -> None:
    assert problems(gb.entry("a", {"used": "ghost"}), gb.entry("b", {"used": "fern"}),
                    gb.entry("c", {"used": "moss"})) == [
        ("grimoire.entries[0].learned.used", "unknown_id"), ("grimoire.entries[1].learned.used", "never_used")]


def test_learned_on_a_beat_names_a_beat_and_states_it_can_reach() -> None:
    assert problems(gb.entry("a", {"beat": "nobody", "is": ["seen"]}),
                    gb.entry("b", {"beat": "d_plain", "is": ["cured_a", "danced"]})) == [
        ("grimoire.entries[0].learned.beat", "unknown_id"), ("grimoire.entries[1].learned.is[1]", "unknown_state")]


def test_learned_that_holds_at_the_start_is_refused() -> None:
    assert problems(gb.entry("a", {"beat": "d_plain", "is": ["unmet"]}),
                    gb.entry("b", {"trust": "wilf", "is": ["wary", "even"]})) == [
        ("grimoire.entries[0].learned.is[0]", "holds_at_start"), ("grimoire.entries[1].learned.is[1]", "holds_at_start")]


def test_learned_on_trust_names_a_patron_and_real_bands() -> None:
    assert problems(gb.entry("a", {"trust": "ghost", "is": ["close"]}),
                    gb.entry("b", {"trust": "wilf", "is": ["fond"]})) == [
        ("grimoire.entries[0].learned.trust", "unknown_id"), ("grimoire.entries[1].learned.is[0]", "unknown_state")]


def test_closes_names_an_earlier_guess_or_gap_on_the_same_page_from_a_written_entry() -> None:
    later = {"beat": "d_plain", "is": ["cured_a"]}
    assert problems(
        gb.entry("fact"), gb.entry("gap", kind="gap"), gb.entry("dew_gap", about="dew", kind="gap"),
        gb.entry("c_unknown", later, closes="ghost"),
        gb.entry("c_fact", later, closes="fact"),
        gb.entry("c_page", later, closes="dew_gap"),
        gb.entry("c_start", closes="gap"),
        gb.entry("c_later", later, closes="gap_after"),
        gb.entry("gap_after", kind="gap"),
        gb.entry("c_ok", later, closes="gap"),
    ) == [("grimoire.entries[3].closes", "unknown_id"), ("grimoire.entries[4].closes", "cannot_close"),
          ("grimoire.entries[5].closes", "cannot_close"), ("grimoire.entries[6].closes", "cannot_close"),
          ("grimoire.entries[7].closes", "cannot_close")]


def test_learned_on_a_recipe_names_a_recipe() -> None:
    assert problems(gb.entry("a", {"recipe": "r_kept"}), gb.entry("b", {"recipe": "r_ghost"})) == [
        ("grimoire.entries[1].learned.recipe", "unknown_id")]


def _way(ident: str, learned: dict[str, Any] | list[dict[str, Any]] | None = None, patron: str = "wilf",
         finishes: bool = False) -> dict[str, Any]:
    e = {**gb.entry(ident), "about": {"way": patron}}
    if learned is not None:
        e["learned"] = learned
    return {**e, "finishes": True} if finishes else e


def test_a_way_page_is_a_patrons() -> None:
    data = gb.content_data([_way("a"), _way("b", patron="ghost"), _way("c", patron="hob")])
    data["villagers"].append({"id": "hob", "name": "Hob", "role": "regular", "source": "draft"})
    assert [(p.where, p.reason) for p in check_grimoire(content_from_data(data), {}, {})] == [
        ("grimoire.entries[1].about.way", "unknown_id"), ("grimoire.entries[2].about.way", "not_patron")]


def test_only_one_entry_finishes_a_way_and_only_one_written_by_a_when() -> None:
    plain = {"beat": "d_plain", "is": ["cured_a"]}
    assert problems(_way("a", plain, finishes=True), _way("b", plain, finishes=True), _way("c", finishes=True),
                    _way("d", {"used": "salt"}, finishes=True), {**gb.entry("e", plain), "finishes": True}) == [
        ("grimoire.entries[1].finishes", "duplicate_finish"), ("grimoire.entries[2].finishes", "cannot_finish"),
        ("grimoire.entries[3].finishes", "cannot_finish"), ("grimoire.entries[4].finishes", "cannot_finish")]


def test_a_list_learned_checks_each_condition_and_holds_at_start_only_as_a_whole() -> None:
    assert problems(gb.entry("a", [{"beat": "d_plain", "is": ["cured_a"]}, {"asked": "wilf", "is": ["never"]}]),
                    gb.entry("b", [{"beat": "nobody", "is": ["seen"]}, {"asked": "ghost", "is": ["never"]}]),
                    gb.entry("c", {"asked": "wilf", "is": ["never"]})) == [
        ("grimoire.entries[1].learned[0].beat", "unknown_id"), ("grimoire.entries[1].learned[1].asked", "unknown_id"),
        ("grimoire.entries[2].learned.is[0]", "holds_at_start")]


def test_learned_on_an_ending_names_an_ending_the_content_has() -> None:
    assert problems(gb.entry("a", [{"ending": "nowhere", "is": ["light"]}])) == [("grimoire.entries[0].learned.ending", "unknown_id")]


def _counting(learned: dict[str, Any] | None, about: dict[str, str]) -> dict[str, Any]:
    return {**gb.entry("a", learned), "about": about, "counts_when_learned": True}


def test_an_entry_that_counts_when_learned_is_learned_and_on_a_way() -> None:
    assert problems(_counting({"trust": "wilf", "is": ["close"]}, {"way": "wilf"})) == []
    assert problems(_counting(None, {"way": "wilf"})) == [("grimoire.entries[0].counts_when_learned", "counts_without_learning")]
    assert problems(_counting({"used": "salt"}, {"ingredient": "salt"})) == [
        ("grimoire.entries[0].counts_when_learned", "counts_off_a_way")]
