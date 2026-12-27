"""Who writes each name on Ebba's list as shipped (design rulings on #94): the beats where each patron lets go without
forgetting, and the shopkeeper's own on the morning Everyone else is all right shows the causeway empty."""
from gotobeds_app.engine import When
from gotobeds_app.services import shipped

LIB = shipped()


def test_each_name_is_written_by_the_beats_where_that_patron_lets_go() -> None:
    keys: dict[str, set[tuple[str | None, tuple[str, ...]]]] = {}
    for e in LIB.content.grimoire.entries:
        if e.about[0] == "list":
            assert isinstance(e.learned, When)
            keys.setdefault(e.about[1], set()).add((e.learned.beat, e.learned.states))
    assert keys == {
        "lettice": {("lettice_coat", ("coat_burns", "coat_dried_burns", "coat_burns_home")),
                    ("lettice_coat_burns_late", ("seen",))},
        "abner": {("abner_maud_water", ("abner_let_go", "abner_gate_goodbye")), ("abner_maud_changing", ("maud_changing",))},
        "bryony": {("nan_undo_gran", ("gran_freed",)), ("bryony_lets_cottage_go", ("seen",)),
                   ("bryony_called_it_off", ("seen",)), ("bryony_called_it_off_late", ("seen",))},
        "wat": {("wat_kit_grow", ("kit_grows",)), ("wat_kit_cough", ("wat_easy_end", "wat_awake_end"))},
        "you": {("allright_causeway", ("seen",))},
    }
