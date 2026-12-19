"""The check on an ending's act (`Line.act`, the words of the button on the card before it):
`act_opens_scene` at `scenes[i].lines[0]` for a scene whose first line is an act, since its button sits on the card
before and a first line has none."""

from collections.abc import Iterator

from ...engine import Content
from ..problem import Problem


def check_acts(content: Content) -> Iterator[Problem]:
    acts = {x.id for x in content.lines if x.act is not None}
    yield from (Problem(f"scenes[{i}].lines[0]", "act_opens_scene") for i, s in enumerate(content.scenes) if s.lines and s.lines[0] in acts)
