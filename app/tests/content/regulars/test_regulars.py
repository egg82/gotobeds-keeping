"""The regulars' signs as shipped (story bible, "The regulars"; design ruling on #96): Hob's sweet churn on day fifteen
comes only once the shop has renewed Kit's ring, so a save that never opened the back room never sees it; on day 215
Hob tells of Abner following Maud into the marsh while Abner's trust is wary or even, in Abner's offer's place; Amos's
pear comes whatever was done. Then the two signs that ride along when their condition first holds (design rulings on #191
and #194): Hob's milk souring on the first name written on Ebba's list, and Bryony, Hob and Amos each coming in by the
front once Ebba stands at the back step."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.content import check_content
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.services import shipped

from tests.content.customers.story_world import story_world

LIB = shipped()
WORLD = story_world(LIB)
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
    assert days[16][engine.Slot.MORNING] == ("lettice_dream", "hob_sweet_churn", "echo_hob_kit_talking", "echo_bryony_tea_never_came",
                                         "echo_wat_kit_renewal_lapsed")
    renewed = replace(morning(16, 1), results=(("wat_kit_renewal", "kit_kept"),), wall=(KIT,),
                      workings=((11, "keeping"),))
    assert engine.counter(renewed, WORLD) == "hob_sweet_churn"
    for untouched, first in (("wat_not_due", "lettice_hook"), ("wat_told", "echo_hob_kit_talking"), ("none", "lettice_hook")):
        never_opened = replace(morning(16, 1), results=(("wat_kit_renewal", untouched),), wall=(KIT,))
        assert engine.counter(never_opened, WORLD) == first, untouched


def test_on_day_215_hob_speaks_in_abner_s_offer_s_place_and_amos_brings_his_pear():
    days = {d.day: d.beats for d in LIB.content.days.played}
    assert days[215][engine.Slot.MORNING][-3:] == ("abner_offer", "hob_follows_abner", "amos_pear")
    for trust, first in ((-1, "hob_follows_abner"), (0, "hob_follows_abner"), (engine.BOND, "abner_offer")):
        state = replace(morning(215, 0), trust=(("abner", trust),))
        assert engine.counter(state, WORLD) == first, trust
    past_offer = days[215][engine.Slot.MORNING].index("abner_offer") + 1
    close = replace(morning(215, past_offer), trust=(("abner", engine.BOND),))
    assert engine.counter(close, WORLD) == "amos_pear"


SEEN = ("hob_sweet_churn", "seen")
AT_STEP = tuple((d, "forgetting") for d in range(100, 100 + engine.WORKINGS_TO_POST[-1]))
"""Just the forgettings that bring her to the back step, from day 100 on: she stands there from the day after the last.
Forgettings cost no years, so no walk into the marsh comes first."""
NAME = (("list_lettice", 60),)
BASKET = (("bryony_asks_seventeen", "left"),)
"""Bryony let go at her day-89 ask, so she brings the basket on day 121 (`bryony_eighteen_anyway`)."""


def _after(day: int, scene: str, **changes: object) -> str | None:
    """The beat the morning of `day` brings once everything ahead of `scene` is behind the player."""
    state = replace(engine.new_game(1, WORLD), day=day, **changes)
    beats = slot_beats(state, WORLD, day, engine.Slot.MORNING)
    if scene not in beats:
        return None
    return engine.counter(replace(state, beat=beats.index(scene)), WORLD)


def test_hob_s_milk_sours_on_a_name_written_once_his_sweet_churn_was_heard() -> None:
    assert _after(33, "hob_milk_sours", learned=NAME, results=(SEEN,)) == "hob_milk_sours"
    assert _after(33, "hob_milk_sours", results=(SEEN,)) != "hob_milk_sours", "no name written"
    assert _after(33, "hob_milk_sours", learned=NAME) != "hob_milk_sours", "his churn was never heard to stay sweet"
    told = (SEEN, ("hob_milk_sours", "seen"))
    assert _after(33, "hob_milk_sours", learned=NAME, results=told) != "hob_milk_sours", "once"


def test_a_later_name_does_not_bring_the_milk_again() -> None:
    names = (*NAME, ("list_abner_water", 70))
    assert _after(33, "hob_milk_sours", learned=names, results=(SEEN,)) == "hob_milk_sours", "the first name was missed"
    told = (SEEN, ("hob_milk_sours", "seen"))
    assert _after(33, "hob_milk_sours", learned=names, results=told) != "hob_milk_sours"


def test_each_regular_comes_by_the_front_on_their_first_visit_once_ebba_is_at_the_step() -> None:
    wary = (("bryony", -1),)
    for day, scene, extra, had in ((121, "bryony_comes_by_front", {"trust": wary}, BASKET), (215, "hob_comes_by_front", {}, ()),
                                   (215, "amos_comes_by_front", {}, ())):
        assert _after(day, scene, workings=AT_STEP, results=had, **extra) == scene, scene
        assert _after(day, scene, workings=AT_STEP[1:], results=had, **extra) != scene, f"{scene}: one post short"
        again = (*had, (scene, "seen"))
        assert _after(day, scene, workings=AT_STEP, results=again, **extra) != scene, f"{scene}: once"


def test_bryony_avoids_the_back_door_once_either_in_her_report_or_in_her_line() -> None:
    wary, even = (("bryony", -1),), (("bryony", 0),)
    front, report = "bryony_comes_by_front", "ebba_post_0"
    assert _after(121, front, workings=AT_STEP, trust=wary, results=BASKET) == front, "a wary Bryony says it"
    assert _after(121, report, workings=AT_STEP, trust=wary, results=BASKET) != report, "and gives no report"
    assert _after(121, front, workings=AT_STEP, trust=even, results=BASKET) != front, "a Bryony who reports does not say it"
    assert _after(121, report, workings=AT_STEP, trust=even, results=BASKET) == report
    told = (*BASKET, (front, "seen"))
    assert _after(121, report, workings=AT_STEP, trust=even, results=told) != report, "the report gives way to the line"
    reported = (*BASKET, (report, "seen"))
    assert _after(121, front, workings=AT_STEP, trust=wary, results=reported) != front, "the line gives way to the report"


def test_a_regular_rides_only_on_a_day_where_a_visit_of_theirs_comes() -> None:
    for day in (124, 184):
        state = replace(engine.new_game(1, WORLD), day=day, workings=AT_STEP)
        assert {"hob_comes_by_front", "amos_comes_by_front"}.isdisjoint(slot_beats(state, WORLD, day, engine.Slot.MORNING)), day
    declined = replace(engine.new_game(1, WORLD), day=247, workings=AT_STEP, results=(("amos_bell", "declined"),))
    assert "amos_comes_by_front" in slot_beats(declined, WORLD, 247, engine.Slot.MORNING), "his echo is his visit"
    assert {r.scene: r.villager for r in LIB.content.days.riding if r.villager} == {
        "bryony_comes_by_front": "bryony", "hob_comes_by_front": "hob", "amos_comes_by_front": "amos", "lettice_hook": "lettice",
        "bryony_grey_hair": "bryony", "bryony_grey_hair_gran_gone": "bryony", "bryony_grey_hair_more": "bryony", "hob_looks_old": "hob", "wilf_gone_old": "wilf"}


def hob_ride_problems(when: engine.When | None, also: tuple[engine.When, ...]) -> set[tuple[str, str]]:
    """What the content check refuses once Hob's front-door scene waits on `when` (the shipped one when None), with `also`."""
    scenes = tuple(replace(s, when=when if when is not None else engine.When(None, ("step",), hold="post", also=also))
                   if s.id == "hob_comes_by_front" else s for s in LIB.content.scenes)
    return {(p.where, p.reason) for p in check_content(replace(LIB.content, scenes=scenes), WORLD.calendar, LIB.cases)}


def ride_where() -> str:
    [riding] = [i for i, r in enumerate(LIB.content.days.riding) if r.scene == "hob_comes_by_front"]
    return f"days.riding[{riding}].scene"


def test_a_riding_scene_with_its_once_and_its_condition_is_accepted() -> None:
    assert hob_ride_problems(None, (engine.When("hob_comes_by_front", ("unmet",)),)) == set()


def test_a_riding_scene_without_its_once_is_refused() -> None:
    assert hob_ride_problems(None, ()) == {(ride_where(), "ride_without_once")}


def test_a_riding_scene_whose_once_is_not_unmet_is_refused() -> None:
    assert hob_ride_problems(None, (engine.When("hob_comes_by_front", ("seen",)),)) == {(ride_where(), "ride_without_once")}


def test_a_riding_scene_without_its_condition_is_refused() -> None:
    bare = engine.When("hob_comes_by_front", ("unmet",))
    assert hob_ride_problems(bare, ()) == {(ride_where(), "ride_without_condition")}