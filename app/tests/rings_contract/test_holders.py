"""A keeping holds only while someone can't let go (story bible, Magic rules, rule 3 and "Two holders?"): a concluding
reply's `lets_go` takes its villager off the ring's holders; the ring stays while another holds on, and leaves the wall,
recorded `"let_go"`, when the last one lets go. A villager who does not hold it letting go changes nothing."""
from gotobeds_app.engine import Hung, Serve, World, apply, content_from_data, new_game
from tests.back_room_contract.build import RING_DUE_DAY, Keeping
from tests.rings_contract.build import Case, content_data, world
from tests.visits_contract.build import calendar


def test_one_holder_of_two_letting_go_leaves_the_ring_hanging_for_the_other() -> None:
    w = world()
    after = apply(new_game(1, w), Serve("v_pat", "c1", "go"), w)
    assert after.wall == (Hung("r", RING_DUE_DAY, ("reg",)),) and after.released == ()
    assert after.results[-1] == ("v_pat", "o_go")


def test_the_last_holder_letting_go_releases_the_keeping() -> None:
    w = world()
    s = apply(new_game(1, w), Serve("v_pat", "c1", "go"), w)
    after = apply(s, Serve("v_reg", "c1", "go"), w)
    assert after.wall == () and after.released == (("r", "let_go"),)


def test_letting_go_of_a_ring_not_held_changes_nothing() -> None:
    d = content_data()
    d["rings"][0]["holders"] = ["pat"]
    w = World(calendar(), content_from_data(d), {"case": Case()}, {"k": Keeping()})
    s = apply(new_game(1, w), Serve("v_pat", "c1", "real"), w)
    after = apply(s, Serve("v_reg", "c1", "go"), w)
    assert after.wall == s.wall == (Hung("r", RING_DUE_DAY, ("pat",)),) and after.released == ()
