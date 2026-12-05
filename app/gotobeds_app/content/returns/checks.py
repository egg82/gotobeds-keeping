"""Every promised remedy is collected (docs/decisions/counter.md, "A promised remedy is set aside, and collected"): the
engine places a visit's return scene when a remedy is set aside for it (`engine/counter/aside.py`), so the check is on
the data that placement reads:

- `no_return` at `visits[i].returns` for a visit a reply of which hands over a remedy and that names no return scene.
- `return_without_hands_over` at `visits[i].returns` for a visit that names one and owes no remedy.
- `unknown_id` at `visits[i].returns` for no scene; `return_shared` there for a scene another visit already names.
- `not_in_cast` at `visits[i].returns` when the scene's `cast` leaves out the visit's villager.
- `return_with_when` at `scenes[j].when` for a return scene with a `when`: the engine alone decides when it comes.

A return scene counts as placed (`checks.py`, placement)."""

from collections.abc import Iterator

from ...engine import Content
from ..problem import Problem


def check_returns(content: Content) -> Iterator[Problem]:
    scenes = {s.id: (j, s) for j, s in enumerate(content.scenes)}
    named: set[str] = set()
    for i, v in enumerate(content.visits):
        where = f"visits[{i}].returns"
        hands = any(r.hands_over is not None for r in v.on_outcome.values())
        if v.returns is None:
            if hands:
                yield Problem(where, "no_return")
            continue
        if not hands:
            yield Problem(where, "return_without_hands_over")
        found = scenes.get(v.returns)
        if found is None:
            yield Problem(where, "unknown_id")
            continue
        if v.returns in named:
            yield Problem(where, "return_shared")
        named.add(v.returns)
        j, scene = found
        if v.villager not in scene.cast:
            yield Problem(where, "not_in_cast")
        if scene.when is not None:
            yield Problem(f"scenes[{j}].when", "return_with_when")
