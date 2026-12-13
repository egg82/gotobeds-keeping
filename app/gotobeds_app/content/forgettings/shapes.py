"""A smoke's answer shape, the smoke's analogue of the bottles' `same_answer`: each winning plan read as the kind and role
(burn, spare, wish or free) of the herb lit, the herb wetted and the two herbs at the ends of the thread cut. Two smokes sharing a
shape are twins. Kind alone would make the shipped Wilf and Bells smokes twins (both light a reed, wet a reed, cut
nothing); with the role they share none. A wish is its own role, never free (docs/decisions/workings.md, "A working may win
with a side effect")."""

from collections.abc import Iterator, Mapping

from ...minigames import forget

Shape = tuple[str, str, tuple[str, ...] | str]


def _label(case: forget.Case, herb_id: str) -> str:
    role = ("burn" if herb_id in case.burn else "spare" if herb_id in case.spare else "wish" if herb_id == case.wish
            else "free")
    return f"{case.herb(herb_id).kind}/{role}"


def answers(case: forget.Case) -> set[Shape]:
    """The shape of every winning plan of `case`."""
    out: set[Shape] = set()
    for plan in forget.winners(case):
        if plan.light is None:
            continue
        tie = next((t for t in case.ties if t.id == plan.cut), None)
        out.add((_label(case, plan.light), _label(case, plan.wet) if plan.wet else "-",
                 tuple(sorted(_label(case, h) for h in tie.herbs)) if tie else "-"))
    return out


def twins(smokes: Mapping[str, forget.Case]) -> Iterator[tuple[str, str, list[Shape]]]:
    """Each pair of smoke ids (later, earlier) with the shapes they share."""
    shapes = {k: answers(c) for k, c in smokes.items()}
    ids = list(shapes)
    for n, later in enumerate(ids):
        for earlier in ids[:n]:
            if shared := shapes[later] & shapes[earlier]:
                yield later, earlier, sorted(shared, key=repr)
