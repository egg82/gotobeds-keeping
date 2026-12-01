"""Who writes each name on Ebba's list as shipped (design rulings on #94): the beat where each patron lets go without
forgetting. Wat's letting go of Kit is in visits not written yet, so his line has no entry."""
from gotobeds_app.content import load_content
from gotobeds_app.engine import When

LIB = load_content()


def test_each_name_is_written_by_the_beats_where_that_patron_lets_go() -> None:
    keys: dict[str, set[tuple[str | None, tuple[str, ...]]]] = {}
    for e in LIB.content.grimoire.entries:
        if e.about[0] == "list":
            assert isinstance(e.learned, When)
            keys.setdefault(e.about[1], set()).add((e.learned.beat, e.learned.states))
    assert keys == {
        "lettice": {("lettice_coat", ("coat_burns", "coat_dried_burns"))},
        "abner": {("abner_maud_water", ("abner_let_go",)), ("abner_maud_changing", ("maud_changing",))},
        "bryony": {("nan_undo_gran", ("gran_freed",)), ("bryony_lets_cottage_go", ("seen",)),
                   ("bryony_called_it_off", ("seen",))},
    }
