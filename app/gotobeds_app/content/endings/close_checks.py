"""The checks on the endings' close and end cards (`engine/content/model_endings.py`, `Close`; docs/decisions/endings.md,
"The ending acknowledges what the player did, then ends"), with a close in content:

- `missing_field` at `endings.endings[i].closing`, `.name` or `.end_card` for an ending without one, since every ending
  then closes, shows its card and stops;
- `unknown_id` at `endings.endings[i].closing[j]` for no scene, and `unplaced_closing` there for a scene that is neither
  placed on a played day nor among the ending's own `scenes`, where the close could never come before it;
- `unknown_id` at `endings.close.<finale|pool>[i].skip[j]` for no ending;
- `step_in_close` at `scenes[k].step` for a close scene with a `step`: only an ending's own placed scenes write the save."""

from collections.abc import Iterator

from ...engine import Content, close_scenes
from ..problem import Problem


def check_close(content: Content) -> Iterator[Problem]:
    endings = content.endings
    if endings is None or endings.close is None:
        return
    scenes = {s.id for s in content.scenes}
    placed = {b for d in content.days.played for beats in d.beats.values() for b in beats}
    for i, e in enumerate(endings.endings):
        where = f"endings.endings[{i}]"
        for field, value in (("closing", e.closing), ("name", e.name), ("end_card", e.end_card)):
            if not value:
                yield Problem(f"{where}.{field}", "missing_field")
        for j, s in enumerate(e.closing):
            if s not in scenes:
                yield Problem(f"{where}.closing[{j}]", "unknown_id")
            elif s not in placed and s not in e.scenes:
                yield Problem(f"{where}.closing[{j}]", "unplaced_closing")
    ids = {e.id for e in endings.endings}
    for part, groups in (("finale", endings.close.finale), ("pool", endings.close.pool)):
        for i, g in enumerate(groups):
            yield from (Problem(f"endings.close.{part}[{i}].skip[{j}]", "unknown_id") for j, x in enumerate(g.skip) if x not in ids)
    named = close_scenes(content)
    yield from (Problem(f"scenes[{k}].step", "step_in_close") for k, s in enumerate(content.scenes) if s.id in named and s.step)


def end_card_lines(content: Content) -> list[tuple[str, str]]:
    """(where, line id) for each ending's end card line: heard in the shop's voice."""
    endings = content.endings.endings if content.endings is not None else ()
    return [(f"endings.endings[{i}].end_card[{j}]", c.line) for i, e in enumerate(endings) for j, c in enumerate(e.end_card)]


def coming_lines(content: Content) -> list[tuple[str, str]]:
    """(where, line id) for the line that sees the last day coming: heard in the shop's voice."""
    coming = None if content.endings is None else content.endings.coming
    return [] if coming is None else [("endings.coming.line", coming.line)]
