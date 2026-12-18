"""A witness that The broker can tell Maud still at the twelfth of October with her yesterday kept (`broker_maud_same`).
Under that scene Abner's trust is 3 exactly: his way finishes only on his offer, which needs him close, and every answer
that would raise him further releases Maud's years, her yesterday or her water. The mix needs the second patron at three
quarters of the first, so Wat must end at 3 or 4 (#1089). This route holds him there by the answers it gives Wat. A trust
change that closes the scene off turns this red, and that is a question for design, not a route to drop."""
from gotobeds_app.engine import ending, trust
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.routes import load_routes
from gotobeds_app.sim.scenes.leanings import Candidate, candidate_player

ENDING_DAY = 284
ROUTE = "Wat and Abner both served for the most trust"
HEAD = (("abner_maud_sleep", "abner_release"), ("abner_maud_yesterday", "abner_sage"), ("abner_maud_years", "none"),
        ("abner_years_again", "left"), ("abner_maud_water", "none"), ("abner_offer", "left"),
        ("wat_kit_renewal", "wat_told"), ("wat_sedge_rings", "girl_lapse"), ("wat_kit_grow", "wat_settled"),
        ("wat_kit_again", "left"), ("wat_teaches_calling", "wat_teaches"), ("wat_teaches_again", "wat_teaches"),
        ("wat_kit_cough", "wat_linctus"))
"""Abner held to the scene's states with his yesterday kept; Wat served without the answers that raise him past 4."""


def test_a_broker_save_with_maud_unchanged_and_her_yesterday_kept_is_reachable():
    lib = shipped()
    w = lib.world()
    route = next(r for r in load_routes(w) if r.name.startswith(ROUTE))
    state = play(lib, 1, "witness", ENDING_DAY, using=candidate_player(w, Candidate((*HEAD, *(a for a in route.aims if a[0] not in dict(HEAD))))),
                 checked=False).state
    reached = ending(state, w)
    assert state.day == ENDING_DAY and reached is not None
    assert (reached.id, trust(state, "abner"), trust(state, "wat")) == ("the_broker", 3, 4)
    assert comes(state, w, "broker_maud_same") and not comes(state, w, "broker_maud_yesterday")
