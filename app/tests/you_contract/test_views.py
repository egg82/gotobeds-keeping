"""A line as the API shows it: the same line reads "Ebba's one" and then the player's name."""
from gotobeds_app.api.line_views import line_view
from gotobeds_app.engine import HandOver, Serve, State, World, apply, new_game

from tests.you_contract import build as b


def read(w: World, state: State) -> str:
    return "".join(s.text for s in line_view(w.content, "l_you", state).spans)


def test_the_view_says_ebbas_one_then_the_name_once_earned() -> None:
    w = b.world()
    assert read(w, new_game(1, w)).startswith("Morning, Ebba's one. Is they in?")
    named = b.named(w, "Ysolde", "she")
    assert read(w, named) == "Morning, Ebba's one. Is she in? Ask her about her jars."
    assert read(w, apply(apply(named, Serve("d_three", "c1", "r2"), w), HandOver("d_three"), w)) == "Morning, Ysolde. Is she in? Ask her about her jars."
