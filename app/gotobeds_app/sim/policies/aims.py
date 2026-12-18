"""What a policy aims each visit at in one run: the aimed visits served as the policy serves them, and the noise, a
seeded roll per visit, that lets an aimed visit slip or a visit it does not aim at go."""

import random
from functools import partial

from gotobeds_app.engine import Visit, World
from gotobeds_app.engine.endings.fixed import fate_routes, fates

from ..branches.placed import LET_GO, placed_days
from ..branches.steer import Aim
from ..branches.trust import trust_aims
from ..scenes.workings import working_aims
from .load import Policy
from .rows import row_aims

HARMFUL_REPLIES = ("works", "calls", "forgets")
"""What a reply may own for a careful player to refuse it: a keeping, a calling back or a forgetting to work at night."""


def fate_outcomes(world: World) -> dict[str, frozenset[str]]:
    """For each visit a list entry meeting a patron's fate reads (`fixed.fate_routes`), the outcomes that write the entry."""
    found: dict[str, set[str]] = {}
    for fate in fates(world):
        for route in fate_routes(world, fate.patron):
            for c in route.conditions:
                if c.beat in world.content.visit_by_id:
                    found.setdefault(c.beat, set()).update(c.states)
    return {beat: frozenset(states) for beat, states in found.items()}


def _result(world: World, visit: Visit, outcome: str) -> str:
    """The result `visit` records once served with `outcome`: that of the releasing it owes, else the outcome itself."""
    releases = visit.on_outcome[outcome].releases
    return outcome if releases is None else world.releases[releases].outcome


def _unharmful(world: World, visit: Visit, meeting: frozenset[str]) -> str:
    """The outcome of `visit` that meets its real problem with no keeping, calling back or forgetting owed, one whose
    result writes a patron's fate (`meeting`) before any other, or the let-go aim when none does."""
    found = [o for o, r in visit.on_outcome.items()
             if r.meets == "real_problem" and all(getattr(r, field) is None for field in HARMFUL_REPLIES)]
    return next((o for o in found if _result(world, visit, o) in meeting), found[0] if found else LET_GO[visit.kind])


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
        writes = fate_outcomes(world)
        return {v.id: _unharmful(world, v, writes.get(v.id, frozenset())) for v in world.content.visits
                if any(r.meets == "real_problem" and (r.credits or v.villager) in patrons for r in v.on_outcome.values())}
    return {}


def _rolls(policy: Policy, aim: str | None, seed: int, visit: Visit, of: str) -> random.Random:
    """The rolls `of` one kind for `visit` alone in the run of `seed`: keyed by the visit's id and shared with no other
    visit, so a visit added, moved or removed leaves every other visit's rolls as they were."""
    return random.Random(f"{seed}:{policy.name}:{aim}:{visit.id}:{of}")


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


def _misread(policy: Policy, visit: Visit, misreads: random.Random) -> str | None:
    """With the policy's `misreads` chance, an outcome of the diagnosis `visit` that does not meet its real problem,
    the plausible wrong remedy a surface symptom points at; None for another kind of visit, a visit whose replies meet no
    real problem (there is none to misread) and the rolls that read it right."""
    wrong = sorted(o for o, r in visit.on_outcome.items() if r.meets != "real_problem")
    real = any(r.meets == "real_problem" for r in visit.on_outcome.values())
    if visit.kind != "diagnosis" or not real or not wrong or misreads.random() >= policy.misreads:
        return None
    return misreads.choice(wrong)


def policy_aims(world: World, policy: Policy, aim: str | None, seed: int) -> tuple[Aim, ...]:
    """The aims of `policy`, aimed at ending `aim`, for the run of `seed`: for each counter visit placed before the
    ending day, in content order, the aimed outcome or the let-go state, or no aim at all (the visit is played as the
    diligent player plays it)."""
    endings = world.content.endings
    assert endings is not None, "policies need endings content"
    rolls = partial(_rolls, policy, aim, seed)
    aimed, days = {**_aimed(world, policy, aim, endings.day), **dict(policy.chooses)}, placed_days(world)
    out: list[Aim] = []
    for visit in world.content.visits:
        roll = rolls(visit, "let_go").random()
        if (visit.kind not in LET_GO and visit.id not in dict(policy.chooses)) or days.get(visit.id, endings.day) >= endings.day:
            continue
        if visit.id in aimed:
            out.append((visit.id, LET_GO.get(visit.kind, "left") if roll < policy.miss else _served(policy, visit, aimed[visit.id], rolls(visit, "diagnosis"))))
        elif roll < policy.neglect:
            out.append((visit.id, LET_GO[visit.kind]))
    left = {v for v, _ in out}
    return (*out, *((v.id, o) for v in world.content.visits if v.id not in left and (o := _misread(policy, v, rolls(v, "misread"))) is not None))
