"""The forgetting rules: how fire spreads through the bundle, what each plan reads as, and what lighting it does. The
prototype's bundle is the reference: its plans and burns are the ones the design's own page printed."""
import pytest

from gotobeds_app.minigames.forget import Plan, Refused, commit, cut, light, reading, start, wet
from tests.minigames.forget.sample import bundle, first


def test_nothing_lit_is_unlit() -> None:
    assert reading(first(), start(first())).status == "unlit"


def test_reed_passes_fire_along_every_tie_and_moss_stops_it() -> None:
    r = reading(first(), Plan("door", None, None))
    assert r.burnt == ("door", "son") and r.via == {"son": "door"}
    assert r.status == "spoiled"


def test_a_cut_tie_stops_the_fire_and_the_forgetting_is_done() -> None:
    r = reading(first(), Plan("door", None, "door_son"))
    assert (r.burnt, r.status, r.verdict) == (("door",), "forgotten", "done")


def test_a_wetted_herb_does_not_catch() -> None:
    assert reading(first(), Plan("door", "son", None)).burnt == ("door",)


def test_lit_on_moss_or_the_wetted_herb_smoulders() -> None:
    assert reading(first(), Plan("wed", None, None)).status == "smoulders"
    assert reading(first(), Plan("door", "door", None)).status == "smoulders"


def test_myrtle_catches_only_from_behind_and_passes_only_ahead() -> None:
    # The knocking's reed fire reaches the coat, but the coat catches only from the search behind it.
    assert reading(bundle(), Plan("knock", "skate", None)).burnt == ("knock",)
    # Lit at the search, the myrtle passes only to the coat ahead, never back to the door it is tied to.
    r = reading(bundle(), Plan("dyke", None, "skate_knock"))
    assert r.burnt == ("dyke", "coat", "knock") and r.via == {"coat": "dyke", "knock": "coat"}


def test_a_burn_herb_left_is_short() -> None:
    assert reading(bundle(), Plan("knock", "skate", "door_skate")).status == "short"
    assert reading(bundle(), Plan("coat", "son", "coat_knock")).status == "short"


def test_keeping_the_wish_and_losing_it_read_apart() -> None:
    kept = reading(bundle(), Plan("door", "skate", "door_son"))
    lost = reading(bundle(), Plan("door", "son", "door_dyke"))
    assert (kept.verdict, sorted(kept.burnt)) == ("wish_kept", ["coat", "door", "dyke", "knock"])
    assert (lost.verdict, sorted(lost.burnt)) == ("wish_lost", ["door", "knock", "skate"])


def test_commit_carries_the_outcome_and_the_herbs_burnt() -> None:
    done = commit(bundle(), Plan("door", "skate", "door_son"))
    assert (done.kind, done.outcome, len(done.burnt)) == ("forgotten", "kept_the_ice", 4)


def test_a_plan_that_does_not_forget_burns_nothing() -> None:
    assert commit(first(), Plan("door", None, None)).burnt == ()
    assert commit(first(), Plan("door", None, None)).kind == "unforgotten"


def test_steps_naming_what_is_not_there_are_refused() -> None:
    with pytest.raises(Refused, match="unknown_herb"):
        light(first(), start(first()), "jory")
    with pytest.raises(Refused, match="unknown_tie"):
        cut(first(), start(first()), "nowhere")
    with pytest.raises(Refused, match="never_burns"):
        wet(first(), start(first()), "wed")
    with pytest.raises(Refused, match="never_burns"):
        commit(first(), Plan("door", "wed", None))


def test_steps_replace_the_last_choice() -> None:
    p = cut(first(), cut(first(), start(first()), "door_wed"), "door_son")
    assert p == Plan(None, None, "door_son")
    assert light(first(), light(first(), p, "door"), None).light is None
