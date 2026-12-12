"""The wild plants only Bryony's routes bring (docs/decisions/trade.md, "Bryony walks the route you pick"): each comes from the
picking event alone, through a route and no other sourcing, and each route brings a plant only inside the months it is real
(the drafted months: docs/decisions/trade.md). Each rule is shown by planting the fault in the shipped content."""
from dataclasses import replace

from gotobeds_app.engine.content import Content
from gotobeds_app.services import shipped

LIB = shipped()
ROUTE_ONLY = ("yarrow", "coltsfoot", "horehound", "willow_bark", "elderberries", "peppermint")
PICKING = ("event", "picking")
REAL_MONTHS: dict[str, tuple[int, int]] = {
    "yarrow": (4, 11), "coltsfoot": (4, 7), "willow_bark": (4, 9), "horehound": (6, 9), "elderberries": (8, 10), "peppermint": (6, 9),
    "sundew": (6, 8),
}
"""The first and last month each route plant is real for an East Anglian fen (the fact-checked draft's seasonality table)."""
ROUTES = {
    "route_holt": ("Holt and churchyard", {"willow_bark": ((4, 15), (9, 9)), "yarrow": ((4, 15), (7, 31))}),
    "route_drove": ("Drove and wash pasture", {"coltsfoot": ((5, 1), (7, 10)), "horehound": ((6, 1), (7, 31)),
                                               "peppermint": ((6, 1), (9, 30)), "yarrow": ((8, 1), (11, 30))}),
    "route_lode": ("Lode bank and third post", {"sundew": ((6, 1), (8, 31))}),
    "route_coldhythe": ("Coldhythe road", {"horehound": ((8, 1), (9, 30)), "elderberries": ((8, 25), (10, 15))}),
}


def route_faults(content: Content) -> list[str]:
    """Each way the content breaks the routes' rules: a route-only plant with a supply but the picking, another sourcing
    bringing it, a route bringing a plant with no window, or a window reaching outside the plant's real months."""
    faults = list[str]()
    for x in ROUTE_ONLY:
        ing = next(i for i in content.ingredients if i.id == x)
        if [(s.kind, s.ref) for s in ing.supplies] != [PICKING]:
            faults.append(f"{x}: supplies")
        faults += [f"{x}: {s.id}" for s in content.sourcing if s.supply.ref != "picking" and any(b == x for b, _ in s.brings)]
    for s in content.sourcing:
        if s.supply.ref != "picking":
            continue
        windowed = {x for x, _, _ in s.windows}
        faults += [f"{s.id}: {x} unwindowed" for x, _ in s.brings if x not in windowed]
        for x, (m1, _), (m2, _) in s.windows:
            first, last = REAL_MONTHS[x]
            if not first <= m1 <= m2 <= last:
                faults.append(f"{s.id}: {x} outside its months")
    return faults


def test_the_shipped_route_plants_come_from_the_routes_alone_in_their_months_and_the_check_has_routes_to_read() -> None:
    assert [s.id for s in LIB.content.sourcing if s.supply.ref == "picking"] == list(ROUTES)
    assert route_faults(LIB.content) == []


def test_the_routes_are_the_four_drafted_with_their_windows() -> None:
    routes = {s.id: (s.name, {x: (a, b) for x, a, b in s.windows}) for s in LIB.content.sourcing if s.supply.ref == "picking"}
    assert routes == ROUTES
    assert all(dict(s.brings) == {x: 1 for x, _, _ in s.windows} for s in LIB.content.sourcing if s.supply.ref == "picking")


def test_sundew_keeps_only_bryonys_own_ask_besides_the_route() -> None:
    sundew = next(i for i in LIB.content.ingredients if i.id == "sundew")
    assert [(s.kind, s.ref) for s in sundew.supplies] == [("forage", "bryony"), PICKING]


def test_a_route_plant_the_herb_bed_also_brings_is_caught() -> None:
    bed = next(s for s in LIB.content.sourcing if s.supply.kind == "herb_bed")
    planted = replace(LIB.content, sourcing=tuple(replace(s, brings=(*s.brings, ("willow_bark", 1))) if s is bed else s
                                                  for s in LIB.content.sourcing))
    assert "willow_bark: herb_bed" in route_faults(planted)


def test_a_route_plant_with_a_second_supply_is_caught() -> None:
    planted = replace(LIB.content, ingredients=tuple(
        replace(i, supplies=(*i.supplies, type(i.supplies[0])("trade", "josiah"))) if i.id == "yarrow" else i for i in LIB.content.ingredients))
    assert "yarrow: supplies" in route_faults(planted)


def test_a_window_outside_the_plants_real_months_is_caught() -> None:
    drove = next(s for s in LIB.content.sourcing if s.id == "route_drove")
    early = tuple(("coltsfoot", (3, 1), b) if x == "coltsfoot" else (x, a, b) for x, a, b in drove.windows)
    planted = replace(LIB.content, sourcing=tuple(replace(s, windows=early) if s is drove else s for s in LIB.content.sourcing))
    assert "route_drove: coltsfoot outside its months" in route_faults(planted)
    late = tuple((x, a, (10, 31)) if x == "horehound" else (x, a, b) for x, a, b in drove.windows)
    planted = replace(LIB.content, sourcing=tuple(replace(s, windows=late) if s is drove else s for s in LIB.content.sourcing))
    assert "route_drove: horehound outside its months" in route_faults(planted)
