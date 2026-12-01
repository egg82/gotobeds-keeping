"""The regulars' signs as shipped (story bible, "The regulars"; design ruling on #97): Hob's sweet churn on day fifteen
comes only once the shop has renewed Kit's ring, so a save that never opened the back room never sees it; on day 215
Hob tells of Abner following Maud into the marsh while Abner's trust is wary or even, in Abner's offer's place; Amos's
pear comes whatever was done."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.content import load_content

LIB = load_content()
WORLD = LIB.world()
KIT = engine.Hung("kit", 240, ("wat",))


def morning(day: int, behind: int) -> engine.State:
    """A save on `day`'s morning with its first `behind` beats behind the player."""
    return replace(engine.new_game(1, WORLD), day=day, beat=behind)


def test_hob_ivy_and_amos_are_regulars_with_a_face_and_a_page():
    regulars = {v.id: v for v in LIB.content.villagers if v.id in ("hob", "ivy", "amos")}
    assert {(v.role, v.portrait) for v in regulars.values()} == {("regular", "hob"), ("regular", "ivy"), ("regular", "amos")}
    assert set(regulars) <= {p.villager for p in LIB.content.book.pages}


def test_hob_s_churn_comes_on_day_fifteen_only_after_kit_s_ring_was_renewed():
    days = {d.day: d.beats for d in LIB.content.days.played}
    assert days[15][engine.Slot.MORNING] == ("lettice_dream", "hob_sweet_churn")
    renewed = replace(morning(15, 1), results=(("wat_kit_renewal", "kit_kept"),), wall=(KIT,),
                      workings=((11, "keeping"),))
    assert engine.counter(renewed, WORLD) == "hob_sweet_churn"
    for untouched in ("wat_not_due", "wat_told", "none"):
        never_opened = replace(morning(15, 1), results=(("wat_kit_renewal", untouched),), wall=(KIT,))
        assert engine.counter(never_opened, WORLD) is None, untouched


def test_on_day_215_hob_speaks_in_abner_s_offer_s_place_and_amos_brings_his_pear():
    days = {d.day: d.beats for d in LIB.content.days.played}
    assert days[215][engine.Slot.MORNING][-3:] == ("abner_offer", "hob_follows_abner", "amos_pear")
    for trust, first in ((-1, "hob_follows_abner"), (0, "hob_follows_abner"), (engine.BOND, "abner_offer")):
        state = replace(morning(215, 0), trust=(("abner", trust),))
        assert engine.counter(state, WORLD) == first, trust
    past_offer = days[215][engine.Slot.MORNING].index("abner_offer") + 1
    close = replace(morning(215, past_offer), trust=(("abner", engine.BOND),))
    assert engine.counter(close, WORLD) == "amos_pear"
