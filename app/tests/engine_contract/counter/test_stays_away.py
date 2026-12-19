"""Someone let down keeps away (`engine/counter/lapsing/stays_away.py`; docs/decisions/counter.md,
"The front room's ordinary customers"): a villager whose patron promise lapsed or was let go is not drawn as an
ordinary customer from the day after until the scene that answers it has gone, and is drawn again after. Their placed
scenes and pinned visits still come, and somebody else fills the slot."""
from dataclasses import replace

from gotobeds_app.engine import Customers, Open, Reached, Slot, State, coming, holding, new_game
from gotobeds_app.engine.counter import visits
from gotobeds_app.engine.counter.lapsing.lapse import lapse
from gotobeds_app.engine.counter.lapsing.let_it_go import let_it_go
from gotobeds_app.engine.counter.lapsing.stays_away import barred
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.engine.commands import LetItGo
from gotobeds_app.services import shipped

W = shipped().world()
C = W.content


def _pool() -> Customers:
    assert C.customers is not None
    return C.customers

SEED = 4
VISIT, ANSWER = "hob_forget", "echo_hob_forget_lapsed"
ENTRY = Open(VISIT, 257, forgets="hob_moss_gone", outcome="hob_forget_owed")
DAYS = tuple(d.day for d in C.days.played)
FRONT = (Slot.MORNING, Slot.AFTERNOON)


def _at(day: int) -> State:
    return replace(new_game(SEED, W), day=day, slot=Slot.MORNING, ledger=(ENTRY,))


def _who(state: State, day: int) -> tuple[str, ...]:
    held, away = holding(state, W), barred(state, W)
    return tuple(C.visit_by_id[v].villager for s in FRONT for v in coming(W, state.seed, day, s, held, away))


def _drawn(state: State, days: tuple[int, ...]) -> dict[int, tuple[str, ...]]:
    return {d: _who(state, d) for d in days}


def test_hob_comes_in_the_control_draw_on_days_after_the_break() -> None:
    came = [d for d, who in _drawn(_at(258), tuple(x for x in DAYS if 258 <= x <= 300)).items() if "hob" in who]
    assert len(came) >= 2, came


def test_a_lapsed_promise_keeps_its_villager_out_until_the_answer_has_gone_and_someone_else_fills_the_slot() -> None:
    before = _at(258)
    lapsed = lapse(before, W, (ENTRY,))
    assert lapsed.stays_away == ((VISIT, 258, 0),)
    after = tuple(d for d in DAYS if d >= 258)
    came, kept = _drawn(before, after), _drawn(lapsed, after)
    assert any("hob" in who for who in came.values())
    assert not any("hob" in who for who in kept.values())
    swapped = [d for d in after if "hob" in came[d] and len(kept[d]) == len(came[d])]
    assert swapped, "somebody else takes the slot on at least one day"


def test_a_promise_let_go_keeps_its_villager_out_from_the_next_day() -> None:
    state = replace(_at(250), ledger=(ENTRY,))
    let = let_it_go(state, W, LetItGo(VISIT))
    assert let.stays_away == ((VISIT, 251, 0),)
    assert _drawn(let, DAYS[:DAYS.index(250) + 1]) == _drawn(state, DAYS[:DAYS.index(250) + 1])
    assert not any("hob" in who for who in _drawn(let, tuple(x for x in DAYS if x > 250)).values())


def test_the_answer_ends_it_and_the_days_up_to_it_keep_their_customers() -> None:
    lapsed = lapse(_at(258), W, (ENTRY,))
    answered = visits.go(replace(lapsed, day=261), W, ANSWER)
    assert answered.stays_away == ((VISIT, 258, 261),)
    up_to = tuple(d for d in DAYS if d <= 261)
    assert _drawn(answered, up_to) == _drawn(lapsed, up_to)
    later = _drawn(answered, tuple(d for d in DAYS if d > 261))
    assert any("hob" in who for who in later.values())


def test_an_answer_shown_once_an_ending_is_fixed_writes_nothing_and_today_keeps_its_customers() -> None:
    lapsed = replace(lapse(_at(258), W, (ENTRY,)), day=261)
    fixed = replace(lapsed, ending=Reached("honest_prices", "patron", "memories"))
    answered = visits.go(fixed, W, ANSWER)
    assert (ANSWER, "seen") in answered.results
    assert answered.stays_away == fixed.stays_away == ((VISIT, 258, 0),)
    closed = visits.go(lapsed, W, ANSWER)
    assert _who(answered, 261) == _who(closed, 261)


def test_their_placed_scenes_still_come() -> None:
    lapsed = lapse(_at(258), W, (ENTRY,))
    assert ANSWER in slot_beats(replace(lapsed, day=261), W, 261, Slot.MORNING)


def test_a_pinned_visit_still_comes_on_its_day() -> None:
    day, visit = next(iter(_pool().pinned.items()))
    who = C.visit_by_id[visit].villager
    state = new_game(SEED, W)
    barred_all = frozenset({(who, 1, 10**6)})
    days = tuple(d for d in DAYS if d != day)

    def came(away: frozenset[tuple[str, int, int]]) -> list[int]:
        return [d for d in days if any(C.visit_by_id[v].villager == who for s in FRONT
                                       for v in coming(W, SEED, d, s, holding(state, W), away))]

    assert visit in coming(W, SEED, day, Slot.MORNING, holding(state, W), barred_all)
    assert came(frozenset()) and not came(barred_all)


def test_an_ordinary_customers_own_promise_keeps_nobody_away() -> None:
    pool = next(v for v in C.visits if v.id in _pool().visits and any(r.hands_over for r in v.on_outcome.values()))
    owes = next(r.hands_over for r in pool.on_outcome.values() if r.hands_over)
    entry = Open(pool.id, 257, owes=owes, outcome=next(o for o, r in pool.on_outcome.items() if r.hands_over))
    assert lapse(replace(_at(258), ledger=(entry,)), W, (entry,)).stays_away == ()
