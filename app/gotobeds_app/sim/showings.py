"""A line plays once a day: no line id is shown twice in one day, unless the scene carrying it is `repeatable`
(docs/decisions.md, "A line plays once per showing"). A showing is a beat at the counter, from when it arrives until the
counter moves to another."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Slot, State, World, counter

from .violation import LINE_TWICE, Violation


def lines_of(world: World, beat: str) -> tuple[tuple[str, ...], bool]:
    """The line ids the page reads for `beat` as it arrives, and whether the beat may come round again in a day."""
    content = world.content
    scene = next((s for s in content.scenes if s.id == beat), None)
    if scene is not None:
        return scene.lines, scene.repeatable
    visit = next(v for v in content.visits if v.id == beat)
    return (*visit.opening, *visit.request), False


@dataclass
class Showings:
    """What one run has shown: the beat at the counter now, and the line ids each beat showed on the day it is on."""
    now: tuple[int, Slot, str] | None = None
    day: int = 0
    shown: dict[str, str] = field(default_factory=lambda: dict[str, str]())
    """Line id to the beat that showed it, today."""

    def record(self, after: State, world: World) -> list[Violation]:
        """Note what `after` puts at the counter; a line already shown today by another showing is a violation."""
        beat = counter(after, world)
        key = None if beat is None else (after.day, after.slot, beat)
        if key == self.now:
            return []
        self.now = key
        if after.day != self.day:
            self.day, self.shown = after.day, {}
        if beat is None:
            return []
        ids, repeatable = lines_of(world, beat)
        found = [Violation(LINE_TWICE, f"day {after.day}: {line} shown by {beat} and by {self.shown[line]}")
                 for line in ids if line in self.shown and not repeatable]
        self.shown.update({line: beat for line in ids})
        return found
