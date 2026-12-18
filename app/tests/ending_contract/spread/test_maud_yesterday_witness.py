"""A witness that Spread thin can tell Maud remembering one yesterday (`spread_maud_yesterday`). With her yesterday
released Abner's way is never started in Spread thin: a started way puts his trust at 4 by his offer's day, the offer
comes, and either answer finishes the way, which is not Spread thin (#1089). So the scene keys his way unstarted and
brings him in itself. This route releases her yesterday with his nights answered by the tonic. A change that closes
the scene off turns this red, and that is a question for design, not a route to drop."""
from gotobeds_app.engine import ending, way_state
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.routes import load_routes
from gotobeds_app.sim.scenes.leanings import Candidate, candidate_player

ENDING_DAY, ABNER = 284, 421
ROUTE = "Abner's nights released, and Maud's years released"
HEAD = (("abner_maud_sleep", "abner_tonic"), ("abner_maud_yesterday", "abner_release_yesterday"), ("abner_maud_years", "none"),
        ("abner_years_again", "left"), ("abner_maud_water", "none"))
"""His nights answered without the release, her yesterday released, her years and water let go."""


def test_a_spread_thin_save_with_maud_s_yesterday_released_hears_it_with_abner_come_in_once():
    lib = shipped()
    w = lib.world()
    route = next(r for r in load_routes(w) if r.name.startswith(ROUTE))
    state = play(lib, 1, "witness", ENDING_DAY, using=candidate_player(w, Candidate((*HEAD, *(a for a in route.aims if a[0] not in dict(HEAD))))),
                 checked=False).state
    reached = ending(state, w)
    assert state.day == ENDING_DAY and reached is not None
    assert (reached.id, way_state(state, w, "abner")) == ("spread_thin", "unstarted")
    on_day = [b for d in w.content.days.played if d.day == ABNER for bs in d.beats.values() for b in bs if comes(state, w, b)]
    assert on_day == ["spread_maud_yesterday"]
    assert [ln for b in on_day for ln in w.content.scene_by_id[b].lines].count("spread_abner_in") == 1
