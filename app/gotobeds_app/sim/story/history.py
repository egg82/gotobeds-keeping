"""What the shopkeeper learns of each villager is written in play (docs/decisions/presentation.md, "Lines carry the
scene in full sentences, and every name is introduced"): every grimoire entry learned by meeting someone (`Met`) or by a
beat reaching the counter (`Shown`) is written in at least one run of the policies the sweep plays (`story/pace.py`). An
entry no run writes is a fact no visit shows, and fails the build instead of never reaching its page."""

from collections.abc import Iterable

from gotobeds_app.engine import Met, Shown, World

from ..run import Failure, Run
from ..violation import HISTORY_WRITTEN, Violation


def shown_entries(world: World) -> tuple[str, ...]:
    """The ids of the entries learned by meeting someone or by a beat being shown, in data order."""
    return tuple(e.id for e in world.content.grimoire.entries if isinstance(e.learned, (Met, Shown)))


def check_history(world: World, runs: Iterable[Run]) -> tuple[Failure, ...]:
    """One failure per such entry that no run in `runs` wrote, in data order."""
    written = {x for run in runs for x, _ in run.state.learned}
    return tuple(Failure(0, "history", Violation(HISTORY_WRITTEN, f"{e} was written in no run"), ())
                 for e in shown_entries(world) if e not in written)
