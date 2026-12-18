"""Lines that play when what they say is so (#1215): the guy Wilf made says Kit helped only while Kit's ring has not
lapsed, and says he coughed once it has; Hob's heifer bawls only after she has calved; the honey pot comes after Amos's
jar and on a day with no scene of Amos's own; the frogspawn vignette is dropped after day 95."""
from dataclasses import replace

from gotobeds_app.engine import RING_STATES, Hung, State, When
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped
from tests.content.test_wat_later_visits import morning

LIB = shipped()
WORLD = LIB.world()
GUY = ("wilf_news_bonfire_guy", "wilf_news_bonfire_guy_jory", "wilf_news_bonfire_guy_cough")
KIT_COUGH_BEATS = ("none", "declined", "wat_linctus", "open", "owed", "wat_easy_end", "wat_awake_end", "kit_to_saltcote")


def _news(villager: str) -> dict[str, When | None]:
    return {n.line: n.when for p in WORLD.content.villagers if p.id == villager for n in p.news}


def _kit(ring: str, beat: str | None) -> State:
    state = morning(274)
    state = replace(state, wall=(Hung("kit", 300, ("wat",)),) if ring == "hung" else (),
                    released=(("kit", ring),) if ring not in ("hung", "unhung") else ())
    return replace(state, results=(("wat_kit_cough", beat),) if beat not in (None, "none") else ())


def test_the_guy_with_kit_is_open_unless_his_ring_lapsed_and_the_coughing_one_only_then() -> None:
    news = _news("wilf")
    seen = 0
    for ring in RING_STATES:
        for beat in KIT_COUGH_BEATS:
            state = _kit(ring, beat)
            open_ = [line for line in GUY if holds(state, WORLD, news[line])]
            assert len(open_) <= 1, (ring, beat, open_)
            if beat in ("none", "declined", "wat_linctus"):
                seen += 1
                assert open_ == ["wilf_news_bonfire_guy_cough" if ring == "lapsed" else "wilf_news_bonfire_guy"], (ring, beat, open_)
    assert seen == 3 * len(RING_STATES)


def test_the_heifer_bawls_only_after_the_calf_is_said() -> None:
    news = _news("hob")
    def said(day: int) -> State:
        return replace(morning(day), said=(("hob_news_heifer_calved", "hob_news_heifer_calved", day),))
    day = next(d for d in range(100, 200) if holds(said(d), WORLD, news["hob_news_green_3"]))
    assert holds(said(day), WORLD, news["hob_news_green_3"])
    assert not holds(morning(day), WORLD, news["hob_news_green_3"])


def test_the_honey_pot_comes_after_amos_s_first_jar_on_a_day_with_no_scene_of_his_own() -> None:
    days = LIB.content.days.played
    first = next(d.day for d in days if any("amos_honey_first" in b for b in d.beats.values()))
    pot = next(d for d in days if any("echo_amos_honey_pot" in b for b in d.beats.values()))
    assert pot.day > first
    scenes = {s.id: s for s in LIB.content.scenes}
    visits = {v.id: v for v in LIB.content.visits}
    ids = [b for bs in pot.beats.values() for b in bs]
    assert not any("amos" in (visits[b].villager if b in visits else "") or (b in scenes and "amos" in scenes[b].cast) for b in ids)


def test_the_frogspawn_idle_line_is_gone_by_day_95() -> None:
    assert LIB.content.idle is not None
    entry = next(e for e in LIB.content.idle.vignettes if e.id == "green_frogspawn")
    assert entry.to_day == 95
