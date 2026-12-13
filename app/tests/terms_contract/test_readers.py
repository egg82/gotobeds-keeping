"""Every term a job offers has a reader (`content/terms/readers.py`, `check_term_readers`), each case planted on a copy
of the shipped data."""
from typing import Any

from gotobeds_app.content.terms.readers import check_term_readers
from gotobeds_app.engine import content_from_data

from tests.terms_contract.test_checks import data


def problems(d: dict[str, Any]) -> list[tuple[str, str, tuple[str, ...]]]:
    content = content_from_data(d)
    ids = [v.id for v in content.visits]
    return [(ids[int(p.where[7:-1])], p.reason, p.detail) for p in check_term_readers(content)]


def unplace(d: dict[str, Any], *beats: str) -> None:
    for day in d["days"]["played"]:
        for slot in ("morning", "afternoon", "night"):
            day[slot] = [b for b in day[slot] if b not in beats]


def place(d: dict[str, Any], day: int, *beats: str) -> None:
    next(x for x in d["days"]["played"] if x.get("day") == day)["morning"][:0] = list(beats)


LETTICE = ("lettice_terms_suppers", "lettice_terms_carters", "lettice_terms_nothing")
SEDGE = ("wat_rings_chestnuts", "wat_rings_spirits", "wat_rings_nothing")


def test_every_shipped_term_has_a_reader() -> None:
    assert problems(data()) == []


def test_a_job_whose_readers_are_gone_is_reported_once_per_kind() -> None:
    d = data()
    unplace(d, *LETTICE)
    assert problems(d) == [("lettice_forget", "term_without_reader", (k,)) for k in ("rarity", "secret", "nothing")]


def test_a_reader_before_the_job_settles_or_after_the_next_job_does_not_count() -> None:
    d = data()
    unplace(d, *LETTICE, *SEDGE)
    place(d, 44, *LETTICE)
    place(d, 89, *SEDGE)
    found = problems(d)
    assert ("lettice_forget", "term_without_reader", ("rarity",)) in found
    assert ("wat_sedge_rings", "term_without_reader", ("nothing",)) in found


def test_a_later_jobs_reader_must_name_the_job() -> None:
    d = data()
    scene = next(s for s in d["scenes"] if s["id"] == "abner_yesterday_salt")
    scene["when"] = scene["when"][0]
    assert problems(d) == [("abner_maud_yesterday", "term_without_reader", ("secret",))]


def test_a_patrons_last_job_is_left_to_the_endings() -> None:
    d = data()
    unplace(d, *LETTICE, "jory_knocks", "lettice_smoke", "lettice_offers_cups", "lettice_cups_again")
    assert problems(d) == []


def test_a_reader_naming_the_job_counts_after_the_next_job_too() -> None:
    d = data()
    for scene in (s for s in d["scenes"] if s["id"] in SEDGE):
        scene["when"][0]["job"] = "wat_sedge_rings"
    unplace(d, *SEDGE)
    place(d, 89, *SEDGE)
    assert problems(d) == []


def test_a_reader_naming_another_job_does_not_read_this_one() -> None:
    d = data()
    scene = next(s for s in d["scenes"] if s["id"] == "abner_yesterday_salt")
    scene["when"][0]["job"] = "abner_maud_sleep"
    assert problems(d) == [("abner_maud_yesterday", "term_without_reader", ("secret",))]
