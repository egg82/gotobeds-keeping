"""A row whose evidence is a case family's record (docs/decisions/counter.md, "A row can be answered from the book"): the
family it names is real, and the case carrying it is asked only by that family, so the record shown under it is always
the asker's own.

- `unknown_id` at `cases.<case id>.features[i].family` for a line no diagnosis visit's request opens on.
- `wrong_family` there, detail the visit ids, for each diagnosis visit of the case whose request opens on another line."""

from collections.abc import Iterator, Mapping

from ...engine import Content
from ...minigames.diagnosis import Case
from ..problem import Problem


def check_family_rows(content: Content, cases: Mapping[str, Case]) -> Iterator[Problem]:
    diagnoses = [v for v in content.visits if v.kind == "diagnosis"]
    families = {v.request[0] for v in diagnoses}
    for case_id, case in cases.items():
        askers = [v for v in diagnoses if v.case == case_id]
        for i, f in enumerate(case.features):
            if f.family is None:
                continue
            where = f"cases.{case_id}.features[{i}].family"
            if f.family not in families:
                yield Problem(where, "unknown_id")
            others = tuple(v.id for v in askers if v.request[0] != f.family)
            if others:
                yield Problem(where, "wrong_family", others)
