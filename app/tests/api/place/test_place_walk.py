"""A walk-through a place keeps open after a played commit (api/place/walk.py): the place holds only which surface and
visit, and reading it serves the save as it stood before the commit, from which the page draws the walk-through again.
One the log does not bear out is dropped, so the place falls back to where the walk-through's Back leads."""
from typing import Any

from tests.api.place.test_place_http import kept as place, serve
from tests.api.place.test_place_screens import write
from tests.api.test_make_http import Maker, Save
from tests.api.test_release_http import release_save, owed_at_night

DIAGNOSIS = {"screen": "diagnosis", "visit": "bryony_gran_tired", "marks": {"bryony_yawning": "yes"},
             "condition": "bryony_sleepless", "remedy": "sleep_tea", "walked": True}


def test_a_diagnosis_walk_through_is_drawn_from_the_save_before_its_serve(make_client: Maker):
    save = Save(make_client)
    serve(save)
    assert write(save, 1, [DIAGNOSIS]) == 204
    kept: dict[str, Any] = place(save)
    assert kept["screens"] == [DIAGNOSIS]
    assert kept["walk"]["state"]["commands"] == 0
    assert kept["walk"]["state"]["counter"]["beat"] == "bryony_gran_tired", "the visit as the surface drew it"
    assert kept["walk"]["unthreading"] is None


def test_a_walk_through_the_log_does_not_bear_out_falls_back(make_client: Maker):
    save = Save(make_client)
    assert write(save, 0, [DIAGNOSIS]) == 204
    assert (place(save)["screens"], place(save)["walk"]) == ([], None), "no command yet: nothing was committed"
    serve(save)
    assert write(save, 1, [{**DIAGNOSIS, "visit": "wilf_eels"}]) == 204
    assert (place(save)["screens"], place(save)["walk"]) == ([], None), "the serve named another visit"
    write(save, 1, [{"screen": "back_room", "table": "said"}, {"screen": "threading", "visit": "bryony_gran_tired", "walked": True}])
    assert (place(save)["screens"], place(save)["walk"]) == ([{"screen": "back_room", "table": "said"}], None), \
        "a serve is not a threading: back to the room, which reads what the command said"


def test_an_open_surface_not_yet_committed_needs_no_walk(make_client: Maker):
    save = Save(make_client)
    write(save, 0, [{**DIAGNOSIS, "walked": False}])
    assert place(save)["walk"] is None and place(save)["screens"][0]["walked"] is False


def test_a_releasing_walk_through_carries_its_keeping_as_it_hung_before(make_client: Maker):
    save = release_save(make_client)
    owed_at_night(save)
    before = save.client.get(f"/api/saves/{save.id}/unthreadings/first").json()
    done = save.send("unthread", {"visit": "v_pat", "charms": ["lead"]}).json()
    assert done["state"]["wall"] == []
    screens = [{"screen": "back_room", "table": "said"}, {"screen": "unthreading", "visit": "v_pat", "plan": ["lead"], "walked": True}]
    assert write(save, done["place"]["after"], screens) == 204
    walk = place(save)["walk"]
    assert walk["unthreading"] == before
    assert [w["visit"] for w in walk["state"]["release_work"]] == ["v_pat"]
