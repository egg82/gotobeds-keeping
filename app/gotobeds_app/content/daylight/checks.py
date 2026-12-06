"""What holds for every daylight form (docs/decisions/workings.md, "Every working has an everyday form at the counter"),
whatever its kind, so a new kind needs a `FORMS` entry and its cases in `forms` and nothing here.

Per visit reply naming a `daylight` form: `unknown_form` at `visits[i].on_outcome.<k>.daylight.kind` for a kind `FORMS`
has no rules for; `not_ask` at `.daylight` on a visit that is not an ask; `unknown_id` at `.daylight.case` for a case the
kind does not have; `not_harm` there, detail the kinds that are not, when a subject the case's goal reaches is not a harm
(a form never works on a villager, an animal or a thing: it reaches the ill itself); `missing_field` at `.daylight.miss` when the case has no guide
and the reply names no line for the asker to say when the form is refused as a miss (a guided case's own steps say what is wrong), and
`unknown_id` there for a line content does not have (the visit's speech checks hold the asker to the villager). Then per played day: `over_busiest`
at `days.played[i].<slot>`, detail `<customers + forms>><busiest>`, when a front slot's ordinary customers plus the
daylight forms it places come to more than the busiest count any played day writes for a slot (none when no day writes one), so a form displaces a
customer and the counter does not grow (each takes the serve hour). Each case's own rules are its kind's checks (the
bottle's: `callings/checks.py`)."""

from collections.abc import Iterator, Mapping

from ...engine import FORMS, Content, Daylit, Slot
from ..problem import Problem

FRONT = (Slot.MORNING, Slot.AFTERNOON)


def _replies(content: Content, forms: Mapping[str, Mapping[str, Daylit]]) -> Iterator[Problem]:
    lines = {x.id for x in content.lines}
    for i, v in enumerate(content.visits):
        for k, r in v.on_outcome.items():
            form = r.daylight
            if form is None:
                continue
            w = f"visits[{i}].on_outcome.{k}.daylight"
            if form.kind not in FORMS:
                yield Problem(f"{w}.kind", "unknown_form")
            if v.kind != "ask":
                yield Problem(w, "not_ask")
            case = forms.get(form.kind, {}).get(form.case)
            if case is None:
                yield Problem(f"{w}.case", "unknown_id")
                continue
            bad = tuple(dict.fromkeys(x for x in case.reaches if x != "harm"))
            if bad:
                yield Problem(f"{w}.case", "not_harm", bad)
            if not case.guided and form.miss is None:
                yield Problem(f"{w}.miss", "missing_field")
            if form.miss is not None and form.miss not in lines:
                yield Problem(f"{w}.miss", "unknown_id")


def _placed(content: Content, beats: tuple[str, ...]) -> int:
    """How many of `beats` perform a daylight form."""
    return sum(1 for b in beats if (v := content.visit_by_id.get(b)) is not None
               and any(r.daylight is not None for r in v.on_outcome.values()))


def _slots(content: Content) -> Iterator[Problem]:
    days = content.days.played
    busiest = max((n for d in days for n in d.customers.values()), default=0)
    for i, d in enumerate(days):
        for slot in FRONT:
            forms = _placed(content, d.beats.get(slot, ()))
            total = d.customers.get(slot, 0) + forms
            if forms and busiest and total > busiest:
                yield Problem(f"days.played[{i}].{slot.value}", "over_busiest", (f"{total}>{busiest}",))


def check_daylight(content: Content, forms: Mapping[str, Mapping[str, Daylit]]) -> tuple[Problem, ...]:
    """Every problem (module docstring), in order. `forms` is each kind's cases by case id, as `FORMS` finds them."""
    return (*_replies(content, forms), *_slots(content))
