"""Which runs the branch check (`branches/check.py`) steers for a gated beat. A base with variants (`Scene.variants`) gets one,
"otherwise": every condition of what it reads (`read_of`) in its first state, so each beat its variants key stands in
the plainest state none of them names (`content/variants/reads.py`), judged on the first condition on such a beat. The
variants are gated beats of their own, so their states get their runs there, and no cross product of the group's
states is played. Every other gated beat gets a run per condition and state its `when` names. A base narrowed to Ebba short of
the back step (the hold's `post`) has the visits whose work brings her nearer let go (`short_of_step`)."""

from gotobeds_app.content.variants.reads import keyed
from gotobeds_app.engine import When, World

from ..placed import LET_GO, placed_days


def runs(world: World, beat: str, conds: tuple[When, ...], states: frozenset[str] | None) -> list[tuple[int, str]]:
    """(condition index, state) for each run steered for `beat`; `states` limits them to those states."""
    base = world.content.scene_by_id.get(beat)
    if base is None or not base.variants:
        return [(i, x) for i, c in enumerate(conds) for x in c.states if states is None or x in states]
    key = keyed(world.content, base)
    i = next((i for i, c in enumerate(conds) if c.beat in key), 0)
    first = conds[i].states[:1]
    return [(i, x) for x in first if states is None or x in states]


def short_of_step(world: World, conds: tuple[When, ...], day: int) -> tuple[tuple[str, str], ...]:
    """Aims that let go each visit placed on or before `day` with a reply owed night work other than a releasing, when a
    condition waits on Ebba's post and does not name the back step; empty otherwise. They go after the conditions' own
    aims, which win on a visit both name."""
    if not any(c.hold == "post" and "step" not in c.states for c in conds):
        return ()
    days = placed_days(world)
    return tuple((v.id, LET_GO[v.kind]) for v in world.content.visits if v.kind in LET_GO and days.get(v.id, day + 1) <= day
                 and any(r.at_night and r.releases is None for r in v.on_outcome.values()))
