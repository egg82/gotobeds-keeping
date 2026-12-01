"""States for the time-preview tests: seeded random play over the visits world, which has played days, deadlines,
closed slots and refusals, so the previews meet commissions, lapses and every kind of beat."""
import random

from gotobeds_app.engine import Command, EndSlot, Next, Refused, State, Wait, WaitFor, World, apply, new_game

from tests.visits_contract import build as b

TARGETS = ["tue", "wed", "thu", "fri", "shut", "dusk", "ghost"]


def command(rng: random.Random) -> Command:
    roll = rng.random()
    if roll < 0.35:
        return Next()
    if roll < 0.75:
        return EndSlot()
    if roll < 0.9:
        return Wait(rng.randint(1, 3))
    return WaitFor(rng.choice(TARGETS))


def played(seed: int, world: World, steps: int) -> list[State]:
    """The new game and every state seeded random play reaches (a refused command is skipped)."""
    rng = random.Random(seed)
    state = new_game(seed, world)
    states = [state]
    for _ in range(steps):
        try:
            state = apply(state, command(rng), world)
        except Refused:
            continue
        states.append(state)
    return states


def worlds() -> list[World]:
    """The standard world, and one with played days close together so commissions open on one and lapse on the next
    (each diagnosis visit is placed once, as checked content requires)."""
    close = ((1, b.day_of(["s_one", "d_one"], ["t_one"], ["s_two"])), (2, b.day_of(["d_three", "d_two"], [], ["d_alt"])),
             (4, b.day_of(["d_free", "t_two"])))
    return [b.standard(), b.world(close)]
