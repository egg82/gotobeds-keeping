"""Nothing kept crosses the step (the story bible's magic rules, the step): a scene or visit that casts a kept person, placed
after the beat that keeps them, and whose `when` lets that beat stand kept, must say it is `outside`, or it is held by
id in `kept_inside.json`. The ledger is #1226's sweep of Bryony: a row whose beat now says `outside`, is gone or no longer
admits her kept is stale, so it only shrinks. The check reads fields (`cast`, `villager`, `when`, `outside`, the days), never
a word of text. Only Bryony is kept by a result a `when` can read; a second kept person is one more row of `KEPT`.
A scene her keeping can never reach is not held: one keyed on an ending the row's `closes` names, or one that needs her
never to have asked, which the visit that keeps her rules out (`closed_endings` reads `closes` back from the content)."""
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from gotobeds_app.engine import Content, Scene, Visit, When
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from gotobeds_app.services import shipped


@dataclass(frozen=True)
class Keeping:
    beat: str
    state: str
    closes: tuple[str, ...]
    """The endings the keeping closes: each needs this person's way finished, and nothing that finishes it can play once
    they have asked (`closed_endings`)."""


KEPT = {"bryony": Keeping("bryony_asks_seventeen", "bryony_kept", ("nine_nights", "led_home"))}
"""Each kept person: the beat whose result keeps them, that result, and the endings it closes."""
LEDGER = Path(__file__).with_name("kept_inside.json")


def admits(when: When | None, beat: str, state: str) -> bool:
    """`when` can hold with `beat` standing `state`: no condition on that beat leaves the state out."""
    return all(state in c.states for c in (when.conditions if when is not None else ()) if c.beat == beat)


def asked_by(content: Content, who: str, beat: str) -> tuple[str, ...]:
    """The states of `asked` that stand once `beat`'s visit has left a result: its `when` names the asking it needs, and an
    asking is never undone. Every state when it names none."""
    visit = next(v for v in content.visits if v.id == beat)
    named = [c.states for c in (visit.when.conditions if visit.when is not None else ()) if c.asked == who]
    return tuple(s for s in ("never", "asked") if all(s in states for states in named))


def can_follow(when: When | None, who: str, asked: Iterable[str]) -> bool:
    """`when` leaves room for `who` standing one of the `asked` states: no condition on their asking rules them all out."""
    return all(set(c.states) & set(asked) for c in (when.conditions if when is not None else ()) if c.asked == who)


def closed_endings(content: Content, who: str, asked: Iterable[str]) -> set[str]:
    """The endings that need `who`'s way finished (a patron's own, or a mix naming it in `finished`), when what finishes
    that way is only scenes that `who` standing one of the `asked` states can no longer see."""
    piece = next(e for e in content.grimoire.entries if e.about == ("way", who) and e.finishes)
    beats: set[str | None] = {c.beat for c in piece.learned.conditions} if isinstance(piece.learned, When) else set()
    finishing = [s for s in content.scenes if s.id in beats]
    if not beats or len(finishing) != len(beats) or any(can_follow(s.when, who, asked) for s in finishing):
        return set()
    return {e.id for e in (content.endings.endings if content.endings is not None else ()) if (e.kind == "patron" and e.patrons == (who,))
            or (e.kind == "mix" and who in e.finished)}


def first_days(days: Iterable[tuple[int, Iterable[str]]]) -> dict[str, int]:
    """The first played day each beat id is placed on."""
    out: dict[str, int] = {}
    for day, ids in days:
        for i in ids:
            out.setdefault(i, day)
    return out


def inside(scenes: Iterable[Scene], visits: Iterable[tuple[str, str, When | None, bool]], reads: Mapping[str, When],
           placed: Mapping[str, int], asked: Mapping[str, tuple[str, ...]],
           kept: Mapping[str, Keeping] = KEPT) -> set[tuple[str, str]]:
    """Every (kind, id) of a scene or visit of a kept person that can play after their keeping, not `outside`."""
    found: set[tuple[str, str]] = set()
    for who, row in kept.items():
        beat, state = row.beat, row.state
        kept_from = placed[beat]
        for s in scenes:
            when = reads.get(s.id, s.when)
            if (who in s.cast and not s.outside and placed.get(s.id, 0) > kept_from and admits(when, beat, state)
                    and can_follow(when, who, asked[who]) and not keyed_on(when, row.closes)):
                found.add(("scene", s.id))
        for vid, villager, when, outdoors in visits:
            if villager == who and not outdoors and placed.get(vid, 0) > kept_from and admits(when, beat, state):
                found.add(("visit", vid))
    return found


def keyed_on(when: When | None, endings: Iterable[str]) -> bool:
    """`when` waits on one of `endings` being the ending reached, or its door."""
    return any({c.ending, c.door} & set(endings) for c in (when.conditions if when is not None else ()))


def shipped_inside(extra: tuple[Scene, ...] = (), kept: Mapping[str, Keeping] = KEPT,
                   more: tuple[Visit, ...] = (), unmarked: bool = False) -> set[tuple[str, str]]:
    """What `inside` finds in the shipped content and the planted `extra` scenes and `more` visits; with `unmarked`, as if
    none said `outside`, which is every scene and visit of a kept person that comes after their keeping."""
    content = shipped().content
    placed = first_days((d.day, (i for ids in d.beats.values() for i in ids)) for d in content.days.played)
    scenes = [replace(s, outside=False) if unmarked else s for s in (*content.scenes, *extra)]
    return inside(scenes, [(v.id, v.villager, v.when, v.outside and not unmarked) for v in (*content.visits, *more)], content.reads,
                  {**placed, **{s.id: 300 for s in (*extra, *more)}}, {w: asked_by(content, w, k.beat) for w, k in kept.items()}, kept)


def held() -> set[tuple[str, str]]:
    return {(r["kind"], r["id"]) for r in json.loads(LEDGER.read_text())["held"]}


def test_every_kept_person_scene_is_outside_or_held_and_every_held_row_is_one() -> None:
    found = shipped_inside()
    assert {("scene", "echo_bryony_reeds_salved_kept"), ("visit", "bryony_reed_cuts")} <= shipped_inside(unmarked=True), \
        "the check saw no beat of a kept person, so it can no longer see them"
    assert (sorted(found - held()), sorted(held() - found)) == ([], []), "new: mark the scene `outside`; stale: delete its row"


def test_the_endings_her_keeping_closes_are_what_the_content_closes() -> None:
    content = shipped().content
    for who, row in KEPT.items():
        asked = asked_by(content, who, row.beat)
        assert asked == ("asked",) and set(row.closes) == closed_endings(content, who, asked), "name what the rules close"
        loose = [replace(s, when=None) if s.id == "bryony_offers_sundew" else s for s in content.scenes]
        assert closed_endings(replace(content, scenes=tuple(loose)), who, asked) == set()


def test_a_scene_keyed_on_a_closed_ending_is_caught_when_the_row_does_not_name_it() -> None:
    nothing = {"bryony": replace(KEPT["bryony"], closes=())}
    assert {("scene", "nine_herald"), ("scene", "led_herald")} <= shipped_inside(kept=nothing)
    only_nine = {"bryony": replace(KEPT["bryony"], closes=("nine_nights",))}
    assert ("scene", "nine_herald") not in shipped_inside(kept=only_nine) and ("scene", "led_herald") in shipped_inside(kept=only_nine)


def test_a_planted_kept_scene_without_outside_is_caught_and_outside_clears_it() -> None:
    content = shipped().content
    base = next(s for s in content.scenes if s.id == "echo_bryony_reeds_salved_kept")
    assert base.outside and ("scene", base.id) not in shipped_inside()
    planted = replace(base, id="planted_kept_inside", outside=False, when=None)
    assert ("scene", "planted_kept_inside") in shipped_inside((planted,))
    assert ("scene", "planted_kept_inside") not in shipped_inside((replace(planted, outside=True),))
    unkept = replace(planted, when=when_from_data([{"beat": "bryony_asks_seventeen", "is": ["declined"]}], "planted"))
    assert ("scene", "planted_kept_inside") not in shipped_inside((unkept,))


def test_a_scene_that_needs_her_never_to_have_asked_is_cleared_and_one_that_does_not_is_caught() -> None:
    base = next(s for s in shipped().content.scenes if s.id == "spread_bryony_route")
    assert ("scene", base.id) not in shipped_inside()
    kept_from = [c for c in base.when.conditions if c.asked is None] if base.when is not None else []
    planted = replace(base, id="planted_asked_never", when=replace(kept_from[0], also=tuple(kept_from[1:])))
    assert ("scene", "planted_asked_never") in shipped_inside((planted,))


def test_a_planted_kept_visit_without_outside_is_caught_and_outside_clears_it() -> None:
    base = next(v for v in shipped().content.visits if v.id == "bryony_reed_cuts")
    assert base.outside and ("visit", base.id) not in shipped_inside()
    planted = replace(base, id="planted_kept_visit", outside=False)
    assert ("visit", "planted_kept_visit") in shipped_inside(more=(planted,))
    assert ("visit", "planted_kept_visit") not in shipped_inside(more=(replace(planted, outside=True),))
