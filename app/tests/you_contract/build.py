"""A world for the player's-name tests, built on the visits fixtures (`tests/visits_contract/stocked.py`): case_a's
`d_three` visit has `slept_a` conclude as an off-book remedy and `cured_a` owe the book remedy `tea`; `worse_a` owes
the off-book `brine`. A line with spans, `l_you`, addresses the player as "Ebba's one" and says a pronoun."""
from gotobeds_app.engine import Name, State, World, apply, content_from_data, new_game

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

ADDRESS = "Ebba's one"


def world() -> World:
    d = s.content_data(b.STANDARD)
    d["lines"].append({"id": "l_you", "speaker": "shop", "mood": "neutral", "source": "draft", "spans": [
        {"text": "Morning, "}, {"text": ADDRESS, "you": "address"}, {"text": ". Is "}, {"text": "they", "you": "subject"},
        {"text": " in? Ask "}, {"text": "them", "you": "object"}, {"text": " about "}, {"text": "their", "you": "possessive"},
        {"text": " jars."}]})
    for visit in d["visits"]:
        if visit["id"] == "d_three":
            visit["on_outcome"]["slept_a"]["off_book"] = True
            visit["on_outcome"]["worse_a"]["off_book"] = True
    d["remedies"][1]["on_hand"] = 1
    d["scenes"][0]["lines"].append("l_you")
    return World(b.calendar(), content_from_data(d), b.cases())


def named(w: World, name: str = "Ysolde", gender: str = "she") -> State:
    return apply(new_game(1, w), Name(name, gender), w)
