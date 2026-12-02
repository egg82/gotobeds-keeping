"""A world for the player's-name tests, built on the visits fixtures (`tests/visits_contract/stocked.py`): case_a's
`d_three` visit has `slept_a` conclude owing nothing, `cured_a` owe `tea`, made from Ebba's recipe, and `worse_a` owe
`brine`, made from the shopkeeper's own recipes (`pickle` and `late`) unless `own` is false. A line with spans, `l_you`, addresses the player as "Ebba's one" and says a pronoun."""
from gotobeds_app.engine import Name, State, World, apply, content_from_data, new_game

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

ADDRESS = "Ebba's one"


def world(own: bool = True) -> World:
    d = s.content_data(b.STANDARD)
    d["lines"].append({"id": "l_you", "speaker": "shop", "mood": "neutral", "source": "draft", "spans": [
        {"text": "Morning, "}, {"text": ADDRESS, "you": "address"}, {"text": ". Is "}, {"text": "they", "you": "subject"},
        {"text": " in? Ask "}, {"text": "them", "you": "object"}, {"text": " about "}, {"text": "their", "you": "possessive"},
        {"text": " jars."}]})
    for recipe in d["recipes"]:
        if recipe["makes"] == "brine" and own:
            recipe["author"] = "you"
    d["remedies"][1]["on_hand"] = 1
    d["scenes"][0]["lines"].append("l_you")
    return World(b.calendar(), content_from_data(d), b.cases())


def named(w: World, name: str = "Ysolde", gender: str = "she") -> State:
    return apply(new_game(1, w), Name(name, gender), w)
