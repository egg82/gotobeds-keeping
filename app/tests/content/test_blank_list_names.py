"""Who writes each name on Ebba's list as shipped (design rulings on #94): the beat where each patron lets go without
forgetting; Wat's when he lets Kit go, released at his third visit or given an easy end at his fourth; the
shopkeeper's own on the morning Everyone else is all right shows the causeway empty. And Amos says what Ebba meant,
once."""
from gotobeds_app.services import shipped
from gotobeds_app.engine import When

LIB = shipped()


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
        "wat": {("wat_kit_grow", ("kit_grows",)), ("wat_kit_cough", ("wat_easy_end",))},
        "you": {("allright_causeway", ("seen",))},
    }


def test_amos_explains_ebbas_saying_once_at_his_pear_whether_or_not_a_name_is_written() -> None:
    [pear] = [s for s in LIB.content.scenes if s.id == "amos_pear"]
    assert pear.when is None and "amos_ebba_saying" in pear.lines
    assert [d.day for d in LIB.content.days.played for b in d.beats.values() if "amos_pear" in b] == [215]
    assert sum("amos_ebba_saying" in s.lines for s in LIB.content.scenes) == 1
