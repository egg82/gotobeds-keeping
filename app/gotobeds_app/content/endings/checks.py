"""The checks on the endings (`engine/content/model_endings.py`) across kinds, and on a `when` that keys on an ending.

`check_endings(content, calendar)`, with endings content: `not_played_day` at `endings.day` for a day no played day is on;
`unknown_id` at `endings.coming.line` for no such line; `unknown_id` at
`calendar.events.<id>.closes_in_ending` for a calendar closure keyed to no ending; per ending, `missing_card` at `endings.endings[i]` for an ending with no scenes (`has_scenes`) and no `card`, and at `.card`
`card_not_needed` for one that has scenes yet still ships a card (so the card goes as the scenes land), `unknown_id` for
a card that is no scene and `card_has_when` for a card with a `when`, which could hold it back; per ending, `unknown_id` at
`endings.endings[i].patrons[j]` for no villager and `not_patron` there for one who is not a patron; `duplicate_ending`
at `endings.endings[i]` for a second ending of the same kind for the same patrons (one shop, one Spread thin, one
Everyone else is all right, one ending per patron and one mix per pair); `before_ending` at `endings.endings[i].figures[j].day`
for a figure's day before the ending day, and `bad_value` at `endings.endings[i].figures[j].post` for a post past
`engine.FAR_POST`, which the window never draws; `unknown_id` at `endings.endings[i].when` for a mix's condition on a
beat that is no visit or scene, or on a ring that is no content ring, and the checks on `fates` and on a `when` on `fate` (`fates.py`); for a condition on `heavier`, `heavier_unended` at it when its `when` names no
ending (the costs still move until one is fixed), at `.heavier` `bad_value` for a list that is not exactly two,
`unknown_id` for a cost not in `engine.COSTS` and `duplicate_id` for one named twice, and `unknown_state` at `.is[j]` for
a cost not in the pair; and `step_unended` at `scenes[i].step` for a scene with a `step` whose
`when` names no ending, since only an ending's own scenes write the save once it is fixed.

`ending_when(content, where, when, beat, is_visit)`, for a `when` on `ending`, on `door` or on `fiction`: `unknown_id` at
`<where>.ending` (or `.door`) for no such ending, or at `<where>.fiction` for a fiction no ending carries; `unknown_state`
at `<where>.is[j]` for a colouring that ending's kind does not have (`engine.colours_of`; for a fiction, no ending
carrying it has), or for a door, for anyone who can never stand at it (a patron's ending: another patron; any other
kind: `engine.NO_DOOR`); for a visit `unsettled_state` there, since the ending is not decided until
its day; and `before_ending` at `<where>` for a beat placed before the ending day, where it could never come."""

from collections.abc import Iterator

from ...engine import COSTS, FAR_POST, NO_DOOR, Calendar, Content, EndingType, When, colours_of, has_scenes
from ..problem import Problem
from .act_checks import check_acts
from .close_checks import check_close
from .fates import check_fate_whens, check_fates


def check_endings(content: Content, calendar: Calendar) -> tuple[Problem, ...]:
    return (*_endings(content, calendar), *check_acts(content))


def _endings(content: Content, calendar: Calendar) -> Iterator[Problem]:
    endings = content.endings
    if endings is None:
        return
    for i, s in enumerate(content.scenes):
        if s.step is not None and (s.when is None or all(c.ending is None for c in s.when.conditions)):
            yield Problem(f"scenes[{i}].step", "step_unended")
    yield from _heavier(content)
    yield from check_fate_whens(content)
    yield from check_close(content)
    ids = {e.id for e in endings.endings}
    for event in calendar.events:
        if event.closes_in_ending is not None and event.closes_in_ending not in ids:
            yield Problem(f"calendar.events.{event.id}.closes_in_ending", "unknown_id")
    if all(d.day != endings.day for d in content.days.played):
        yield Problem("endings.day", "not_played_day")
    if endings.coming is not None and endings.coming.line not in {x.id for x in content.lines}:
        yield Problem("endings.coming.line", "unknown_id")
    roles = {v.id: v.role for v in content.villagers}
    seen: set[tuple[str, frozenset[str]]] = set()
    for i, e in enumerate(endings.endings):
        where = f"endings.endings[{i}]"
        for j, p in enumerate(e.patrons):
            if p not in roles:
                yield Problem(f"{where}.patrons[{j}]", "unknown_id")
            elif roles[p] != "patron":
                yield Problem(f"{where}.patrons[{j}]", "not_patron")
        for k, f in enumerate(e.figures):
            if f.day is not None and f.day < endings.day:
                yield Problem(f"{where}.figures[{k}].day", "before_ending")
            if f.post is not None and f.post > FAR_POST:
                yield Problem(f"{where}.figures[{k}].post", "bad_value")
        beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
        rings = {r.id for r in content.rings}
        if e.when is not None and any(c.beat not in beats if c.ring is None else c.ring not in rings for c in e.when.conditions):
            yield Problem(f"{where}.when", "unknown_id")
        yield from _card(content, e, where)
        yield from check_fates(content, e, where)
        key = (e.kind, frozenset(e.patrons))
        if key in seen:
            yield Problem(where, "duplicate_ending")
        seen.add(key)


def _heavier(content: Content) -> Iterator[Problem]:
    gated = [(f"visits[{i}].when", v.when) for i, v in enumerate(content.visits)]
    gated += [(f"scenes[{i}].when", s.when) for i, s in enumerate(content.scenes)]
    for where, when in gated:
        found = () if when is None else when.conditions
        for k, c in enumerate(found):
            if c.heavier is None:
                continue
            at = where if len(found) == 1 else f"{where}[{k}]"
            if all(x.ending is None for x in found):
                yield Problem(at, "heavier_unended")
            pair = _cost_pair(c.heavier)
            if isinstance(pair, str):
                yield Problem(f"{at}.heavier", pair)
            yield from (Problem(f"{at}.is[{j}]", "unknown_state")
                        for j, x in enumerate(c.states) if not isinstance(pair, str) and x not in pair)


def _cost_pair(costs: tuple[str, ...]) -> tuple[str, ...] | str:
    """The pair if it is two distinct known costs, else the reason it is refused."""
    if len(costs) != 2:
        return "bad_value"
    if any(x not in COSTS for x in costs):
        return "unknown_id"
    return "duplicate_id" if costs[0] == costs[1] else costs


def _card(content: Content, e: EndingType, where: str) -> Iterator[Problem]:
    scenes = {s.id: s for s in content.scenes}
    if e.card is not None and e.card in scenes and scenes[e.card].when is not None:
        yield Problem(f"{where}.card", "card_has_when")
    if e.card is not None and e.card not in scenes:
        yield Problem(f"{where}.card", "unknown_id")
    if has_scenes(content, e):
        if e.card is not None:
            yield Problem(f"{where}.card", "card_not_needed")
    elif e.card is None:
        yield Problem(where, "missing_card")


def _at_door(content: Content, e: EndingType) -> tuple[str, ...]:
    """Who can stand at ending `e`'s door: the other patrons, for a patron's own ending; nobody, for any other."""
    if e.kind != "patron":
        return (NO_DOOR,)
    return tuple(v.id for v in content.villagers if v.role == "patron" and v.id not in e.patrons)


def _can(content: Content, when: When) -> tuple[str, tuple[str, ...] | None]:
    """The field the `when` keys on, and the states it can stand in when reached; None when it names nothing."""
    endings = () if content.endings is None else content.endings.endings
    if when.fiction is not None:
        carriers = [e for e in endings if when.fiction in e.fiction]
        return "fiction", tuple(x for e in carriers for x in colours_of(e.kind)) if carriers else None
    named, field = (when.door, "door") if when.door is not None else (when.ending, "ending")
    e = next((e for e in endings if e.id == named), None)
    if e is None:
        return field, None
    return field, _at_door(content, e) if field == "door" else colours_of(e.kind)


def ending_when(content: Content, where: str, when: When, beat: str, is_visit: bool) -> Iterator[Problem]:
    endings = content.endings
    field, can = _can(content, when)
    if endings is None or can is None:
        yield Problem(f"{where}.{field}", "unknown_id")
        return
    for j, x in enumerate(when.states):
        if x not in can:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")
    placed = next((d.day for d in content.days.played for beats in d.beats.values() if beat in beats), None)
    if placed is not None and placed < endings.day:
        yield Problem(where, "before_ending")
