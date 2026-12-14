"""The shipped worse winners (docs/decisions/workings.md, "A working may win with a side effect"): Josiah's and Mrs Cobb's
bottles each name a `side` subject, the old horse and the linnet, caught only by a bottle that forgets the pins, and
Amos's smoke names the myrtle as its `wish`. Each keeps its clean winners, has a worse winner that seals with its own
outcome, and that outcome is replied by the visit and echoed on its own. Hob's dairy names no side: forgetting the
pins there stays a miss."""
from gotobeds_app.minigames import bottle, forget
from gotobeds_app.minigames.ring.solver import MAX_WIN_SHARE
from gotobeds_app.services import shipped

LIB = shipped()
SIDES = {"josiah_stable": ("horse", "josiah_stable_horse", "josiah_bottle", 2),
         "cobb_doorstep": ("linnet", "cobb_doorstep_linnet", "cobb_bottle", 3)}


def _echoes(visit: str, outcome: str) -> list[tuple[str, frozenset[str]]]:
    found: list[tuple[str, frozenset[str]]] = []
    for s in LIB.content.scenes:
        if s.echo and s.when is not None:
            for c in s.when.conditions:
                if c.beat == visit and outcome in c.states:
                    found.append((s.id, frozenset(c.states)))
    return found


def _replied(visit: str, outcome: str) -> bool:
    return outcome in LIB.content.visit_by_id[visit].on_outcome


def test_the_two_bottles_keep_their_clean_winners_and_win_worse_with_their_side() -> None:
    for cid, (subject, outcome, visit, clean) in SIDES.items():
        case = LIB.callings[cid].case
        check = bottle.check_case(case)
        assert check.ok, (cid, check.failures)
        assert case.side is not None and (case.side.subject, case.side.outcome) == (subject, outcome)
        assert len(bottle.winners(case)) == clean and check.win_share <= MAX_WIN_SHARE
        worse = bottle.side_winners(case)
        assert min(len(w) for w in worse) == len(bottle.winners(case)[0]) - 1, "the clean bottle less its pins"
        assert any(w + ("pins",) in bottle.winners(case) for w in worse), cid
        assert {bottle.seal(case, bottle.Plan(w)).outcome for w in worse} == {outcome}
        assert _replied(visit, outcome) and _replied(visit, case.outcome)


def test_hob_s_dairy_names_no_side_so_forgetting_the_pins_stays_a_miss() -> None:
    hob = LIB.callings["hob_dairy"].case
    assert hob.side is None and bottle.side_winners(hob) == ()
    assert [c for c, k in LIB.callings.items() if k.case.side is not None] == list(SIDES)


def test_amos_s_smoke_names_the_myrtle_as_its_wish_and_burning_it_wins_worse() -> None:
    smoke = LIB.forgettings["amos_sickroom"]
    assert (smoke.wish, smoke.spare) == ("myrtle", ())
    assert smoke.outcomes == {"wish_kept": "amos_sickroom_bound", "wish_lost": "amos_sickroom_head"}
    outcomes = {forget.commit(smoke, p).outcome for p in forget.winners(smoke)}
    assert outcomes == {"amos_sickroom_bound", "amos_sickroom_head"}
    assert _replied("amos_smoke", "amos_sickroom_head") and _replied("amos_smoke", "amos_sickroom_bound")


def test_each_worse_outcome_has_echoes_of_its_own_three_for_the_horse_one_for_the_others() -> None:
    for visit, clean, worse in (("josiah_bottle", "josiah_stable_made", "josiah_stable_horse"),
                                ("cobb_bottle", "cobb_doorstep_made", "cobb_doorstep_linnet"),
                                ("amos_smoke", "amos_sickroom_bound", "amos_sickroom_head")):
        own = [sid for sid, states in _echoes(visit, worse) if clean not in states]
        assert len(own) == (3 if visit == "josiah_bottle" else 1), (visit, own)
    assert {sid for sid, _ in _echoes("josiah_bottle", "josiah_stable_horse")} == {"echo_break_97c", "echo_break_113c", "echo_josiah_round_horse"}
    assert {sid for sid, _ in _echoes("cobb_bottle", "cobb_doorstep_linnet")} == {"echo_break_193a", "echo_break_209c"}
