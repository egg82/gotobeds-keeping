"""The player's name: the first command, its refusals, replay, how a line says it, and the first remedy of their own
recipe that earns it. Fixtures: `build.py`."""
import json

import pytest

from gotobeds_app.engine import (GENDERS, NAME_MAX, HandOver, Name, Next, Refused, Serve, State, World, apply, from_wire, new_game,
                                 replay, said, to_wire)

from tests.visits_contract import build as vb
from tests.you_contract import build as b

SLEPT = Serve("d_three", "c2", "r2")  # concludes slept_a: nothing to hand over
CURED = Serve("d_three", "c1", "r1")  # owes tea: Ebba's recipe
WORSE = Serve("d_three", "c1", "r2")  # owes brine: the shopkeeper's own recipe


def words(w: World, state: State) -> str:
    line = next(x for x in w.content.lines if x.id == "l_you")
    return "".join(said(state, sp) for sp in line.spans)


def test_the_wire_form_round_trips_and_is_documented() -> None:
    assert to_wire(Name("Ysolde", "she")) == ("name", {"name": "Ysolde", "gender": "she"})
    assert from_wire(*json.loads(json.dumps(to_wire(Name("Zoë", "they"))))) == Name("Zoë", "they")


@pytest.mark.parametrize("payload", [{}, {"name": "A"}, {"name": "A", "gender": "she", "x": "y"}, {"name": 1, "gender": "she"}])
def test_a_malformed_payload_is_refused(payload: dict[str, object]) -> None:
    with pytest.raises(Refused) as caught:
        from_wire("name", payload)
    assert caught.value.reason == "bad_payload"


def test_naming_sets_the_name_and_gender_and_nothing_else() -> None:
    w = b.world()
    start = new_game(1, w)
    after = apply(start, Name("Ysolde", "she"), w)
    assert (after.name, after.gender, after.earned_name, after.turn) == ("Ysolde", "she", False, 1)
    assert after.stock == start.stock and after.day == start.day


@pytest.mark.parametrize("name", ["Åsa", "Zoë", "日本語", "Mary-Jane O'Neil", "Ana María", "Dr. Who", "A", "x" * NAME_MAX,
                                  "Ł" * NAME_MAX, "Zoé"])
def test_generous_names_are_accepted(name: str) -> None:
    assert b.named(b.world(), name).name == name


@pytest.mark.parametrize("name", ["", " ", " Ann", "Ann ", "An  n", "x" * (NAME_MAX + 1), "Ann2", "<b>", "Ann\n", "Ann\t",
                                  "-Ann", "'Ann", "Ann_", "Ann​", "😀", "Ann/Bob", "Ann\x00"])
def test_a_bad_name_is_refused(name: str) -> None:
    w = b.world()
    assert vb.refusal(new_game(1, w), Name(name, "she"), w) == "bad_name"


@pytest.mark.xfail(strict=True, reason="#1100: a name may end on a joiner")
@pytest.mark.parametrize("name", ["Ab'", "Ann-", "Ann.", "Ab’"])
def test_a_name_ending_on_a_joiner_is_refused(name: str) -> None:
    w = b.world()
    assert vb.refusal(new_game(1, w), Name(name, "she"), w) == "bad_name"


@pytest.mark.parametrize("gender",["", "She", "xe", "other", "she "])
def test_a_gender_outside_the_set_is_refused(gender: str) -> None:
    w = b.world()
    assert vb.refusal(new_game(1, w), Name("Ysolde", gender), w) == "bad_gender"


def test_every_offered_gender_is_accepted() -> None:
    assert GENDERS == ("she", "he", "they")
    assert [b.named(b.world(), "Ysolde", g).gender for g in GENDERS] == list(GENDERS)


def test_it_is_only_ever_the_first_command() -> None:
    w = b.world()
    assert vb.refusal(b.named(w), Name("Other", "he"), w) == "not_at_start"
    assert vb.refusal(apply(new_game(1, w), Next(), w), Name("Ysolde", "she"), w) == "not_at_start"


def test_the_name_replays_with_the_log() -> None:
    w = b.world()
    log = [Name("Ysolde", "they"), Next(), SLEPT]
    assert replay(1, log, w) == replay(1, [from_wire(*to_wire(c)) for c in log], w)
    assert (replay(1, log, w).name, replay(1, log, w).gender) == ("Ysolde", "they")


def test_a_line_calls_the_player_ebbas_one_until_the_name_is_earned() -> None:
    w = b.world()
    assert words(w, new_game(1, w)) == "Morning, Ebba's one. Is they in? Ask them about their jars."
    assert words(w, b.named(w)) == "Morning, Ebba's one. Is she in? Ask her about her jars."
    assert words(w, b.named(w, "Ysolde", "he")).endswith("Is he in? Ask him about his jars.")


def test_a_line_uses_the_name_once_it_is_earned() -> None:
    w = b.world()
    earned = apply(b.named(w), WORSE, w)
    assert words(w, earned) == "Morning, Ysolde. Is she in? Ask her about her jars."


def test_a_span_with_no_you_is_never_touched() -> None:
    w = b.world()
    plain = next(x for x in w.content.lines if x.id == "l_out").spans[0]
    assert said(apply(b.named(w), SLEPT, w), plain) == plain.text


def test_a_remedy_of_ebbas_recipe_earns_nothing_and_a_serve_with_no_remedy_earns_nothing() -> None:
    w = b.world()
    start = b.named(w)
    handed = apply(start, CURED, w)  # held, so handed over at once
    assert handed.ledger == () and handed.earned_name is False
    assert apply(start, SLEPT, w).earned_name is False


def test_a_remedy_of_the_players_own_recipe_handed_over_earns_the_name_and_a_second_changes_nothing() -> None:
    w = b.world()
    owed = vb.owing(b.named(w), w, WORSE, "brine")
    assert owed.earned_name is False  # promised, not yet sold
    handed = apply(owed, HandOver("d_three"), w)
    assert handed.earned_name is True
    again = apply(apply(handed, Next(), w), Next(), w)
    assert again.earned_name is True


def test_the_trigger_reads_the_recipe_not_the_remedy_text() -> None:
    w = b.world(own=False)
    assert apply(b.named(w), WORSE, w).earned_name is False  # the same remedy, Ebba's recipe
