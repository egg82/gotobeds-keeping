"""The vignettes' repeat readout (`Readout.repeats`): a run counts per season the slots that closed on a vignette and
the ones that said a vignette the run had already said, in that season or an earlier one; the ordinary customers' (`Readout.customer_shares`), which
prints each season's share of repeats beside `REPEAT_TARGET` and whether it is over, never failing (#429); and the check that a line plays once a day (`sim/showings.py`) goes red on a planted
repeat, and stays quiet on the shipped day one; and the customers' rounds (`sim/story/rounds.py`): a planted draw that jumps a round goes red, and the shipped draw holds it (#475)."""
from collections import defaultdict
from dataclasses import replace


from gotobeds_app.engine import EndSlot, Make, Next, Serve, World, apply, new_game
from gotobeds_app.sim.story.rounds import Rounds
from gotobeds_app.sim.showings import Showings
from gotobeds_app.sim.violation import Violation
from tests.sim_contract.lib import day_one_world, library

LABEL, BACK = "sleep_tea_label", "bryony_back_for_tea"


def _day_one(world: World) -> list[list[Violation]]:
    """What recording each state of day one's guided route (the serve with the label straight after it, the make for her, the
    label read, Bryony's return in the afternoon) finds."""
    state, showings, found = new_game(1, world), Showings(), list[list[Violation]]()
    for command in (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next(), EndSlot()):
        state = apply(state, command, world)
        found.append(showings.record(state, world))
    return found


def _sharing_label_lines(world: World, repeatable: bool) -> World:
    scenes = tuple(replace(s, lines=next(x for x in world.content.scenes if x.id == LABEL).lines, repeatable=repeatable)
                   if s.id == BACK else s for s in world.content.scenes)
    return replace(world, content=replace(world.content, scenes=scenes))


def test_a_scene_repeating_another_scenes_lines_the_same_day_goes_red():
    found = _day_one(_sharing_label_lines(day_one_world(), False))
    assert [len(f) for f in found] == [0, 0, 0, 2]
    assert [v.detail for v in found[3]] == [f"day 1: {line} shown by {BACK} and by {LABEL}" for line in ("sleep_tea_label", "sleep_tea_recipe")]


ROUND_SEASON = "winter"


def _winter_visits() -> dict[str, list[str]]:
    world = library().world()
    pool = world.content.customers
    assert pool is not None
    out = defaultdict[str, list[str]](list)
    for c in pool.of(ROUND_SEASON):
        if c.day is None:
            out[world.content.visit_by_id[c.visit].villager].append(c.visit)
    assert len(out) >= 3 and any(len(v) >= 2 for v in out.values())
    return out


def _slots(*slots: tuple[int, list[str]]) -> Rounds:
    world, rounds = library().world(), Rounds()
    for day, visits in slots:
        rounds.slot(world, ROUND_SEASON, day, visits)
    return rounds


def _free_day() -> int:
    played = library().world().content.played_by_day
    return next(d for d in range(1, 60) if d not in played)


def test_a_villager_drawn_twice_while_another_who_could_have_come_has_not_is_a_jump() -> None:
    by = _winter_visits()
    twice = next(v for v, xs in by.items() if len(xs) >= 2)
    day = _free_day()
    planted = _slots((day, [by[twice][0]]), (day, [by[twice][1]]))
    assert planted.jumped == 1 and planted.spread[ROUND_SEASON] == 2, "the control: a planted draw goes red"
    fair = _slots((day, [xs[0] for xs in by.values()]), (day, [by[twice][1]]))
    assert fair.jumped == 0 and fair.spread[ROUND_SEASON] <= 1


def test_a_visit_coming_again_while_the_season_holds_an_unseen_one_is_a_repeat() -> None:
    world = library().world()
    pool = world.content.customers
    assert pool is not None
    thaw = {c.visit for c in pool.of("thaw")}
    both = sorted(c.visit for c in pool.of(ROUND_SEASON) if c.visit in thaw)
    day, later = _free_day(), next(d for d in range(60, 200) if d not in world.content.played_by_day)
    rounds = Rounds()
    rounds.slot(world, ROUND_SEASON, day, [both[0]])
    rounds.slot(world, "thaw", later, [both[0]])
    assert rounds.repeated == 1, "the control: a winter visit again in the thaw, with the thaw's unseen left, goes red"
    spent = Rounds(seen={c.visit for c in pool.of("thaw")} - {both[1]})
    spent.slot(world, "thaw", later, [both[1]])
    spent.slot(world, "thaw", later, [both[0]])
    assert spent.repeated == 0, "once the thaw's unseen visits have all come, a seen one may come again"
