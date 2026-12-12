"""The search never expands a state that provably cannot finish the owed remedy (`sim/guarantee/prune.py`), and the prune is
sound: on the fixtures the book tests use, a search with it and one without reach the same verdict, found or no path."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, Open, Slot, State, World
from gotobeds_app.sim.guarantee import fork
from gotobeds_app.sim.guarantee.exempt import book_home
from gotobeds_app.sim.guarantee.prune import hopeless
from tests.guarantee_contract.test_book_away import REMEDY, VISIT
from tests.guarantee_contract.test_book_later import LIB, taken

BUDGET = 400_000


def _never(state: State, world: World, entry: Open) -> bool:
    return False


def _verdict(after: State, w: World, monkeypatch: pytest.MonkeyPatch, pruned: bool) -> tuple[bool | None, int]:
    entry = next(o for o in after.ledger if o.visit == VISIT)
    monkeypatch.setattr(fork, "hopeless", hopeless if pruned else _never)
    searched = fork.search(fork.fork_at(after, VISIT), LIB, w, entry, BUDGET)
    return searched.found, searched.states


OPEN = range(300, 301)
AWAY_TO_DUE = tuple((d, "keeping") for d in (151, 152, 167, 169, 180, 188))


def _by_heart_after(after: State, w: World) -> State:
    recipe = next(r for r in w.content.recipes if r.makes == REMEDY)
    return replace(after, made=((recipe.id, len(recipe.hours)),))


def _cases() -> dict[str, tuple[State, World]]:
    """The accepted state of each, every one of them on the fixtures `test_book_later.py` and `test_book_away.py` use."""
    out = {
        "late absence leaves no day": taken(194, 201)[1:],
        "absence known at acceptance": taken(196, 201)[1:],
        "book home in time": taken(194, 201, OPEN)[1:],
        "book away to the due day": taken(190, 193, OPEN, AWAY_TO_DUE)[1:],
        "no counter hours left": taken(194, 194, OPEN)[1:],
    }
    away, w = out["book away to the due day"]
    out["by heart while the book is away"] = (_by_heart_after(away, w), w)
    return out


@pytest.mark.parametrize("name", list(_cases()))
def test_a_search_with_the_prune_reaches_the_verdict_one_without_does(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    after, w = _cases()[name]
    with_prune, without = _verdict(after, w, monkeypatch, True), _verdict(after, w, monkeypatch, False)
    assert with_prune[0] is without[0] and with_prune[0] is not None
    assert with_prune[1] <= without[1]


def _pruned(name: str, monkeypatch: pytest.MonkeyPatch, world: World | None = None) -> tuple[list[State], bool | None]:
    """The states the prune cut in the search of case `name` (in `world`, the case's own by default), and its verdict."""
    after, w = _cases()[name]
    w = world or w
    cut: list[State] = []

    def spy(state: State, wo: World, entry: Open) -> bool:
        cut_here = hopeless(state, wo, entry)
        cut.extend([state] * cut_here)
        return cut_here
    entry = next(o for o in after.ledger if o.visit == VISIT)
    monkeypatch.setattr(fork, "hopeless", spy)
    return cut, fork.search(fork.fork_at(after, VISIT), LIB, w, entry, BUDGET).found


def test_the_cases_cover_both_verdicts_and_the_prune_fires(monkeypatch: pytest.MonkeyPatch) -> None:
    assert {_verdict(a, w, monkeypatch, True)[0] for a, w in _cases().values()} == {True, False}
    cut, found = _pruned("late absence leaves no day", monkeypatch)
    assert found is False and cut


def test_the_prune_does_not_depend_on_the_book_in_the_exemptions_counterfactual(monkeypatch: pytest.MonkeyPatch) -> None:
    """With `book_away_days` 0 the world has no absences, so the states the book alone made hopeless are not hopeless, and
    one with no counter hours left at all still is."""
    cut, _ = _pruned("late absence leaves no day", monkeypatch)
    after, w = _cases()["late absence leaves no day"]
    entry = next(o for o in after.ledger if o.visit == VISIT)
    assert not any(hopeless(s, book_home(w), entry) for s in cut)
    empty = replace(after, day=entry.due + 1, hours_left=SLOT_HOURS[Slot.MORNING])
    assert hopeless(empty, book_home(w), entry)


def test_a_state_holding_the_remedy_or_with_it_set_aside_is_never_pruned(monkeypatch: pytest.MonkeyPatch) -> None:
    cut, _ = _pruned("late absence leaves no day", monkeypatch)
    after, w = _cases()["late absence leaves no day"]
    entry = next(o for o in after.ledger if o.visit == VISIT)
    state = cut[0]
    assert hopeless(state, w, entry)
    assert not hopeless(replace(state, stock=(*state.stock, (REMEDY, 1))), w, entry)
    aside = replace(state, ledger=tuple(replace(o, set_aside=True) if o.visit == VISIT else o for o in state.ledger))
    assert not hopeless(aside, w, entry)
