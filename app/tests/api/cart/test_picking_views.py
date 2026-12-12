"""Bryony's routes as the page gets them (docs/decisions/trade.md, "Bryony walks the route you pick"): the route cards bring
today's goods and no more, the slip's prompt and the line for a route picked come from the server, wary or not, and the
tied line reaches `closing`. Shipped content: day 80 is Wed 22 Apr (the first picking Wednesday), day 192 Wed 12 Aug."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import LineView
from gotobeds_app.api.play_views import state_view
from gotobeds_app.api.views.routes.picking import route_prompt, walked_line
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.api.views.sourcing import sourcing_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
WARY = (("bryony", -1),)
TIED = (("ring", "bryony"),)


def _at(day: int, slot: engine.Slot = engine.Slot.AFTERNOON, **fields: object) -> engine.State:
    return replace(engine.new_game(1, WORLD), day=day, slot=slot, hours_left=4, **fields)


def _text(line: LineView) -> str:
    return "".join(s.text for s in line.spans)


def test_each_route_card_brings_only_what_is_in_season_today() -> None:
    cards = {c.id: c for c in sourcing_view(_at(192), WORLD) if c.route}
    assert sorted(cards) == sorted(s.id for s in WORLD.content.sourcing if engine.is_route(WORLD, s) and engine.brings_on(WORLD, s, 192))
    holt = cards["route_holt"]
    assert [b.ingredient.id for b in holt.brings] == [x for x, _ in engine.brings_on(WORLD, next(s for s in WORLD.content.sourcing if s.id == "route_holt"), 192)]
    assert [b.ingredient.id for b in holt.brings] == ["comfrey"], "valerian is out of its window in August"
    assert {h.id for h in holt.holdings if h.kind == "ingredient"} == {"comfrey"}
    assert not any(c.route for c in sourcing_view(_at(192, engine.Slot.MORNING), WORLD))


def test_the_line_under_the_strip_names_the_carts_goods_never_a_routes() -> None:
    line = state_view(1, _at(80), WORLD).week_cart
    assert line is not None and line.startswith("Next cart, Friday: "), line
    assert "Josiah's cart today" not in line and "Comfrey" not in line


def test_a_route_out_of_season_is_not_a_card() -> None:
    assert "route_lode" not in {c.id for c in sourcing_view(_at(115), WORLD)}
    assert "route_lode" in {c.id for c in sourcing_view(_at(122), WORLD)}


def test_the_slip_prompt_is_the_servers_and_follows_the_wary_morning() -> None:
    plain, wary = route_prompt(_at(80), WORLD), route_prompt(_at(80, trust=WARY), WORLD)
    assert plain is not None and wary is not None and _text(plain) != _text(wary)
    assert _text(plain).startswith("Bryony has the basket over her arm")
    assert _text(wary).startswith("Ebba's routes are pencilled inside the drawer")
    assert route_prompt(_at(81), WORLD) is None, "Thursday: no routes"
    assert route_prompt(engine.apply(_at(80), engine.Source("route_holt"), WORLD), WORLD) is None, "walked: nothing left to pick"
    assert route_prompt(_at(80, engine.Slot.MORNING), WORLD) is None
    assert route_prompt(_at(80, asked=TIED), WORLD) is None, "tied: the herb bed, no prompt"


def test_the_line_for_a_route_picked_is_walked_or_walked_wary_and_only_for_a_route() -> None:
    for trust, start in (((), "Bryony takes the basket and goes"), (WARY, "Bryony's basket is on the step, empty")):
        before = _at(80, trust=trust)
        command = engine.Source("route_holt")
        after = engine.apply(before, command, WORLD)
        lines = walked_line(before, after, command, WORLD)
        assert len(lines) == 1 and _text(lines[0]).startswith(start)
        assert [_text(x) for x in said_lines(before, after, command, WORLD)[0]] == [_text(lines[0])]
    bed = engine.Source("herb_bed")
    assert walked_line(_at(80), engine.apply(_at(80), bed, WORLD), bed, WORLD) == []


def test_the_tied_line_reaches_the_page_as_the_closing_once_the_tie_closes_the_picking() -> None:
    shown = state_view(1, _at(80, engine.Slot.MORNING, asked=TIED), WORLD)
    assert shown.slot_done and shown.closing is not None
    assert _text(shown.closing) == 'Bryony stops in the doorway with the empty basket on her arm. "I can\'t walk Ebba\'s routes any more. You know why."'
    untied = state_view(1, _at(80, engine.Slot.MORNING), WORLD).closing
    assert untied is None or "walk Ebba's routes" not in _text(untied)
    assert shown.route_prompt is None


def test_the_strip_does_not_say_picking_once_the_tie_closes_the_walks() -> None:
    def names(state: engine.State) -> list[list[str]]:
        return [d.day.village_names for d in state_view(1, state, WORLD).week]
    open_, tied = names(_at(80)), names(_at(80, asked=TIED))
    assert open_[0] == ["Picking"] and "Picking" in sum(open_, [])
    assert "Picking" not in sum(tied, []), "the walks have stopped: the strip names no picking"
    assert "picking" not in {e.id for d in state_view(1, _at(80, asked=TIED), WORLD).week for e in d.day.events}
    assert "picking" in {e.id for d in state_view(1, _at(80), WORLD).week for e in d.day.events}
