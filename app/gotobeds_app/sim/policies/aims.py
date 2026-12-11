"""What a policy aims each visit at in one run: the aimed visits served as the policy serves them, and the noise, a
seeded roll per visit, that lets an aimed visit slip or a visit it does not aim at go."""

import random

from gotobeds_app.engine import Visit, World

from ..branches.placed import LET_GO, placed_days
from ..branches.steer import Aim
from ..branches.trust import trust_aims
from ..scenes.workings import working_aims
from .load import Policy
from .rows import row_aims

HARMFUL_REPLIES = ("works", "calls", "forgets")
"""What a reply may own for a careful player to refuse it: a keeping, a calling back or a forgetting to work at night."""


def _unharmful(visit: Visit) -> str:
    """The outcome of `visit` that meets its real problem with no keeping, calling back or forgetting owed, or the
    let-go aim when none does."""
    found = (o for o, r in visit.on_outcome.items()
             if r.meets == "real_problem" and all(getattr(r, field) is None for field in HARMFUL_REPLIES))
    return next(found, LET_GO[visit.kind])


def _let_down(world: World, patron: str | None, aimed: dict[str, str]) -> dict[str, str]:
    """`aimed`, except that each ask of `patron` is promised and left owed, and each diagnosis served with an outcome that
    meets neither the real problem nor the request, so it earns no trust."""
    for visit in world.content.visits:
        if visit.villager != patron or visit.id not in aimed:
            continue
        flat = next((o for o, r in visit.on_outcome.items() if r.meets == "neither"), None)
        if visit.kind == "ask":
            aimed[visit.id] = "owed"
        elif visit.kind == "diagnosis" and flat is not None:
            aimed[visit.id] = flat
    return aimed


def _aimed(world: World, policy: Policy, aim: str | None, end: int) -> dict[str, str]:
    """Each visit the policy aims at, with the outcome that serves it: for `"trust"`, the row's patrons' visits served for
    the most trust, with what the row needs beyond trust laid over them (`rows.py`)."""
    patrons = {v.id for v in world.content.villagers if v.role == "patron"}
    if policy.serves == "trust":
        row = next(e for e in (world.content.endings.endings if world.content.endings else ()) if e.id == aim)
        return row_aims(world, row, {beat: state for p in row.patrons for beat, state in trust_aims(world, p, "close", end - 1)})
    if policy.serves == "workings":
        return _let_down(world, policy.lets_down, working_aims(world))
    if policy.serves == "real_problems":
        return {v.id: _unharmful(v) for v in world.content.visits
                if any(r.meets == "real_problem" and (r.credits or v.villager) in patrons for r in v.on_outcome.values())}
    return {}


def _wrong(visit: Visit, aimed: str, rng: random.Random) -> str:
    """A plausible wrong outcome for the diagnosis `visit`: another of the outcomes the case's remedies reach (each has a
    reply in `on_outcome`) than `aimed`; `aimed` when it has no other."""
    others = sorted(set(visit.on_outcome) - {aimed})
    return rng.choice(others) if others else aimed


def _served(policy: Policy, visit: Visit, outcome: str, slips: random.Random) -> str:
    """`outcome`, or, with the policy's `diagnosis_error` chance for a diagnosis, a plausible wrong one."""
    if visit.kind != "diagnosis" or policy.diagnosis_error == 0.0 or slips.random() >= policy.diagnosis_error:
        return outcome
    return _wrong(visit, outcome, slips)


def policy_aims(world: World, policy: Policy, aim: str | None, seed: int) -> tuple[Aim, ...]:
    """The aims of `policy`, aimed at ending `aim`, for the run of `seed`: for each counter visit placed before the
    ending day, in content order, the aimed outcome or the let-go state, or no aim at all (the visit is played as the
    diligent player plays it)."""
    endings = world.content.endings
    assert endings is not None, "policies need endings content"
    rng = random.Random(f"{seed}:{policy.name}:{aim}")
    slips = random.Random(f"{seed}:{policy.name}:{aim}:diagnosis")
    aimed, days = {**_aimed(world, policy, aim, endings.day), **dict(policy.chooses)}, placed_days(world)
    out: list[Aim] = []
    for visit in world.content.visits:
        roll = rng.random()
        if visit.kind not in LET_GO or days.get(visit.id, endings.day) >= endings.day:
            continue
        if visit.id in aimed:
            out.append((visit.id, LET_GO[visit.kind] if roll < policy.miss else _served(policy, visit, aimed[visit.id], slips)))
        elif roll < policy.neglect:
            out.append((visit.id, LET_GO[visit.kind]))
    return tuple(out)
