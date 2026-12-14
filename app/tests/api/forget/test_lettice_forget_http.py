"""Lettice's forgetting over HTTP on the shipped content (design ruling on #82): a played game that made one sleep tea
reaches her fourth ask on day 41, the night's listing names the label the burn will blank, and once the bundle burns
that recipe shows on the mortar sheet as a blank label and the costs count the memory spent."""
from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Maker, Save


def _to_her_ask(state: engine.State, world: engine.World) -> engine.Command | None:
    at_counter = engine.counter(state, world)
    if at_counter == "lettice_forget":
        return None
    if not state.made and any(r.id == "sleep_tea" for r in engine.makeable(state, world)):
        return engine.Make("sleep_tea")
    return engine.Next() if at_counter else engine.EndSlot()


def _to_night_with_valerian(state: engine.State, world: engine.World) -> engine.Command | None:
    """On to the night, tending the herb bed on the way so the forgotten tea can be made again in the morning."""
    if state.slot is engine.Slot.NIGHT:
        return None
    if state.slot is engine.Slot.AFTERNOON and state.held("valerian") == 0:
        return engine.Source("herb_bed")
    return engine.Next() if engine.counter(state, world) else engine.EndSlot()


def test_the_burn_names_the_label_it_blanks_and_the_mortar_sheet_shows_it_blank(make_client: Maker) -> None:
    save = Save(make_client)
    world = world_of(save)
    seed(save, lambda s: _to_her_ask(s, world))
    picks = {p["pick"]: [(n["ingredient"]["id"], n["count"]) for n in p["needs"]] for p in save.state()["counter"]["picks"]}
    assert picks["lettice_forget_owed"] == [("sage", 1), ("bog_myrtle", 1)], "the plants her bundle binds are shown before she is promised it"
    assert save.send("choose", {"visit": "lettice_forget", "pick": "lettice_forget_owed"}).status_code == 200
    seed(save, lambda s: _to_night_with_valerian(s, world))
    [work] = save.state()["forget_work"]
    assert (work["forgetting"], work["fewest"], work["blanks"], work["workable"]) == ("lettice_brother", 1, ["Sleep tea"], True)
    assert [(n["ingredient"]["id"], n["count"], n["short"]) for n in work["needs"]] == [("sage", 1, 0), ("bog_myrtle", 1, 0)]
    done = save.send("burn", {"visit": "lettice_forget", "light": "door", "wet": None, "cut": "door_son"}).json()
    state = done["state"]
    assert done["meets"] == "request" and state["costs"]["memories_spent"] == 1  # the counter's row of blank labels
    seed(save, lambda s: None if s.slot is not engine.Slot.NIGHT else engine.EndSlot())
    sheet = save.state()["recipes"]
    assert [r["forgotten"] for r in sheet if r["id"] == "sleep_tea"] == [True], "the mortar sheet's blank label"
