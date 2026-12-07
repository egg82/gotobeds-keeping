"""The load-time checks across kinds, as pure functions (the reasons and their `where` paths: `content/__init__.py`)."""

from collections import Counter
from collections.abc import Iterator, Mapping

from ..engine import BANDS, Calendar, Content, Paid, Term, Visit
from ..minigames.diagnosis import Case, check_case
from .arrivals.checks import check_arrivals
from .news.checks import check_speaker_news
from .problem import Problem
from .riding.checks import check_riding
from .when_checks import conditions
from .placement.checks import check_placement, check_quiet_thursday
from .customers.checks import check_customers
from .exits.checks import check_exits
from .years_marks.checks import check_years_marks, marks_lines
from .days_passed.checks import check_days_passed, fragments
from .returns.checks import check_returns
from .source_checks import check_sourcing
from .supply_checks import check_supply


def _refs(content: Content, calendar: Calendar, cases: Mapping[str, Case]) -> Iterator[Problem]:
    villagers = {v.id for v in content.villagers}
    lines = {x.id for x in content.lines}
    ingredients = {x.id for x in content.ingredients}
    remedies = {x.id for x in content.remedies}
    rings = {x.id for x in content.rings}
    holders = {x.id: x.holders for x in content.rings}
    patrons = {x.id for x in content.villagers if x.role == "patron"}
    events = {e.id for e in calendar.events}
    for i, line in enumerate(content.lines):
        if line.speaker != "shop" and line.speaker not in villagers:
            yield Problem(f"lines[{i}].speaker", "unknown_id")
    for i, ing in enumerate(content.ingredients):
        for j, s in enumerate(ing.supplies):
            known = events if s.kind == "event" else villagers
            if s.ref is not None and s.ref not in known:
                yield Problem(f"ingredients[{i}].from[{j}]", "unknown_id")
    for i, v in enumerate(content.visits):
        w = f"visits[{i}]"
        if v.villager not in villagers:
            yield Problem(f"{w}.villager", "unknown_id")
        if v.case is not None and v.case not in cases:
            yield Problem(f"{w}.case", "unknown_id")
        for field, ids in (("opening", v.opening), ("request", v.request)):
            yield from (Problem(f"{w}.{field}[{j}]", "unknown_id") for j, x in enumerate(ids) if x not in lines)
        yield from (Problem(f"{w}.news[{j}].line", "unknown_id") for j, n in enumerate(v.news) if n.line not in lines)
        yield from (Problem(f"{w}.on_outcome.{k}.line", "unknown_id") for k, r in v.on_outcome.items() if r.line not in lines)
        yield from (Problem(f"{w}.on_outcome.{k}.hands_over", "unknown_id") for k, r in v.on_outcome.items()
                    if r.hands_over is not None and r.hands_over not in remedies)
        yield from (Problem(f"{w}.on_outcome.{k}.promised[{j}]", "unknown_id") for k, r in v.on_outcome.items()
                    for j, x in enumerate(r.promised) if x not in lines)
        yield from (Problem(f"{w}.on_outcome.{k}.works", "unknown_id") for k, r in v.on_outcome.items()
                    if r.works is not None and r.works not in rings)
        yield from (Problem(f"{w}.on_outcome.{k}.asker", "unknown_id") for k, r in v.on_outcome.items()
                    if r.asker is not None and r.asker != "shop" and r.asker not in villagers)
        yield from (Problem(f"{w}.on_outcome.{k}.lets_go", "unknown_id" if r.lets_go not in holders else "not_a_holder")
                    for k, r in v.on_outcome.items() if r.lets_go is not None and v.villager not in holders.get(r.lets_go, ()))
        yield from (Problem(f"{w}.on_outcome.{k}.pays.{x}", "unknown_id") for k, r in v.on_outcome.items()
                    for x, _ in r.pays if x not in ingredients)
        yield from (Problem(f"{w}.on_outcome.{k}.credits", "not_patron" if r.credits in villagers else "unknown_id")
                    for k, r in v.on_outcome.items() if r.credits is not None and r.credits not in patrons)
        yield from (Problem(f"{w}.picks[{j}].lines[{m}]", "unknown_id") for j, p in enumerate(v.picks)
                    for m, x in enumerate(p.lines) if x not in lines)
        yield from (Problem(f"{w}.hangs[{j}]", "unknown_id") for j, x in enumerate(v.hangs) if x not in rings)
        yield from (Problem(f"{w}.offers[{j}]", "unknown_id") for j, x in enumerate(v.offers) if x not in ingredients)
        yield from (Problem(f"{w}.wants[{j}]", "unknown_id") for j, x in enumerate(v.wants) if x not in remedies)
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    yield from (Problem(f"{at}.beat", "unknown_id") for i, v in enumerate(content.visits)
                for at, c in conditions(v.when, f"visits[{i}].when") if c.beat is not None and c.beat not in beats)
    for i, s in enumerate(content.scenes):
        yield from (Problem(f"scenes[{i}].cast[{j}]", "unknown_id") for j, x in enumerate(s.cast) if x not in villagers)
        yield from (Problem(f"scenes[{i}].lines[{j}]", "unknown_id") for j, x in enumerate(s.lines) if x not in lines)
        yield from (Problem(f"{at}.beat", "unknown_id") for at, c in conditions(s.when, f"scenes[{i}].when")
                    if c.beat is not None and c.beat not in beats)
        if s.lets_go is not None and not any(x in holders.get(s.lets_go, ()) for x in s.cast):
            yield Problem(f"scenes[{i}].lets_go", "unknown_id" if s.lets_go not in holders else "not_a_holder")
        if s.guides_make is not None and s.guides_make not in {r.id for r in content.recipes}:
            yield Problem(f"scenes[{i}].guides_make", "unknown_id")
        yield from (Problem(f"scenes[{i}].wants.{k}", "unknown_id") for k, x, known in (() if s.wants is None else (
            ("recipe", s.wants.recipe, {r.id for r in content.recipes}), ("event", s.wants.event, events),
            *((k, getattr(s.wants, k), lines) for k in ("line", "come", "now", "later", "short", "let_go")))) if x not in known)
    for i, r in enumerate(content.recipes):
        w = f"recipes[{i}]"
        yield from (Problem(f"{w}.inputs.{x}", "unknown_id") for x, _ in r.inputs if x not in ingredients)
        if r.makes not in remedies:
            yield Problem(f"{w}.makes", "unknown_id")
        if r.unchanged is not None and r.unchanged not in lines:
            yield Problem(f"{w}.unchanged", "unknown_id")
    yield from (Problem(f"rings[{i}].villager", "unknown_id") for i, r in enumerate(content.rings) if r.villager not in villagers)
    yield from (Problem(f"rings[{i}].kept", "unknown_id") for i, r in enumerate(content.rings)
                if r.kept is not None and r.kept not in villagers)
    yield from (Problem(f"rings[{i}].holders[{j}]", "unknown_id") for i, r in enumerate(content.rings)
                for j, x in enumerate(r.holders) if x not in villagers)
    yield from (Problem(f"days.played[{i}].skip_line", "unknown_id") for i, d in enumerate(content.days.played)
                if d.skip_line is not None and d.skip_line not in lines)
    yield from (Problem(f"rumours[{i}].line", "unknown_id") for i, r in enumerate(content.rumours) if r.line not in lines)
    yield from (Problem(f"{w}.aftermath", "unknown_id") for w, line in _aftermaths(content) if line not in lines)


def _aftermaths(content: Content) -> list[tuple[str, str]]:
    """(where, line id) for each scene's and visit's `aftermath`."""
    beats = [(f"scenes[{i}]", s.aftermath) for i, s in enumerate(content.scenes)]
    beats += [(f"visits[{i}]", v.aftermath) for i, v in enumerate(content.visits)]
    return [(w, line) for w, line in beats if line is not None]


def _speech(content: Content) -> Iterator[Problem]:
    by_id = {x.id: x for x in content.lines}
    heard: set[str] = set()
    request_lines = {x for v in content.visits if v.kind == "diagnosis" for x in (*v.request, *((v.again,) if v.again else ()), *((v.again_signs,) if v.again_signs else ()), *(n.line for n in v.news))} | {n.line for v in content.villagers for n in v.news}
    speakers = [(f"visits[{i}]", v.lines, {v.villager}) for i, v in enumerate(content.visits)]
    speakers += [(f"scenes[{i}]", (*s.lines, *((s.leaves,) if s.leaves else ())), set(s.cast)) for i, s in enumerate(content.scenes)]
    speakers += [(f"recipes[{i}]", (r.unchanged,), set[str]()) for i, r in enumerate(content.recipes) if r.unchanged]
    speakers += [(f"villagers[{i}].news", tuple(n.line for n in v.news), {v.id}) for i, v in enumerate(content.villagers)]
    speakers += [(f"scenes[{i}].wants", (s.wants.line, s.wants.come, s.wants.now, s.wants.later, s.wants.short, s.wants.let_go), set[str]()) for i, s in enumerate(content.scenes) if s.wants]
    speakers += [(f"days.played[{i}]", (d.skip_line,), set[str]()) for i, d in enumerate(content.days.played) if d.skip_line]
    speakers += [(f"{w}.aftermath", (line,), set[str]()) for w, line in _aftermaths(content)]
    speakers += [(f"rumours[{i}]", (r.line,), {v.id for v in content.villagers}) for i, r in enumerate(content.rumours)]
    signs = content.assessor.signs if content.assessor is not None else ()
    speakers += [("figure", (content.figure.passing, content.figure.jar), set[str]())] if content.figure is not None else []
    speakers += [(f"assessor.signs[{i}]", (g.line,), set[str]()) for i, g in enumerate(signs)]
    vignettes = (*content.idle.vignettes, *content.idle.warm, *content.idle.once) if content.idle is not None else ()
    speakers += [(f"idle.vignettes[{i}]", (g.line,), {v.id for v in content.villagers}) for i, g in enumerate(vignettes)]
    speakers += [(f"shelves[{i}].clue", s.clue, set[str]()) for i, s in enumerate(content.shelves)]
    speakers += [(f"exits.{k}", xs, set[str]()) for k, xs in (content.exits or {}).items()]
    speakers += [(f"villagers[{i}].arrival", v.arrival, {v.id}) for i, v in enumerate(content.villagers)]
    endings = content.endings.endings if content.endings is not None else ()
    speakers += [(f"endings.endings[{i}].end_card", tuple(c.line for c in e.end_card), set[str]()) for i, e in enumerate(endings)]
    speakers += [(where, (x,), set[str]()) for where, x in (*fragments(content), *marks_lines(content))]
    for where, ids, cast in speakers:
        for x in ids:
            heard.add(x)
            line = by_id.get(x)
            if line is not None and line.speaker != "shop" and line.speaker not in cast:
                yield Problem(f"{where}:{x}", "wrong_speaker")
    for i, line in enumerate(content.lines):
        if line.id not in heard:
            yield Problem(f"lines[{i}]", "unused_line")
        elif line.linked and line.id not in request_lines:
            yield Problem(f"lines[{i}]", "links_outside_request")


def _case_pieces(case: Case) -> dict[str, set[str]]:
    return {"feature": {f.id for f in case.features}, "condition": {c.id for c in case.conditions},
            "remedy": {r.id for r in case.remedies}}


def _diagnosis(v: Visit, w: str, content: Content, case: Case) -> Iterator[Problem]:
    outcomes = {r.outcome for r in case.remedies}
    yield from (Problem(f"{w}.on_outcome", "missing_outcome", (o,)) for o in sorted(outcomes - set(v.on_outcome)))
    yield from (Problem(f"{w}.on_outcome.{k}", "unknown_outcome") for k in v.on_outcome if k not in outcomes)
    pieces = _case_pieces(case)
    by_id = {x.id: x for x in content.lines}
    said = [(f"{w}.request[{j}]", x) for j, x in enumerate(v.request)] + [(f"{w}.news[{j}]", n.line) for j, n in enumerate(v.news)]
    for at, x in said:
        for k, span in enumerate(by_id[x].spans if x in by_id else ()):
            for m, p in enumerate(span.points_at):
                if p.id not in pieces[p.kind]:
                    yield Problem(f"{at}:{x}.spans[{k}].points_at[{m}]", "unknown_id")
    if v.guided and not any(by_id[x].linked for x in v.request if x in by_id):
        yield Problem(f"{w}.request", "guided_without_links")


def _ask(v: Visit, w: str) -> Iterator[Problem]:
    picked = [p.outcome for p in v.picks]
    yield from (Problem(f"{w}.on_outcome", "missing_outcome", (o,)) for o in picked if o not in v.on_outcome)
    yield from (Problem(f"{w}.on_outcome.{k}", "unknown_outcome") for k in v.on_outcome if k not in picked)
    yield from (Problem(f"{w}.on_outcome.{k}.works", "ask_without_work") for k, r in v.on_outcome.items()
                if not r.at_night and r.daylight is None and not r.concludes)


def _visits(content: Content, cases: Mapping[str, Case]) -> Iterator[Problem]:
    ingredients = {x.id: x for x in content.ingredients}
    for i, v in enumerate(content.visits):
        w = f"visits[{i}]"
        if v.case is not None and v.case in cases:
            yield from _diagnosis(v, w, content, cases[v.case])
        if v.kind == "ask":
            yield from _ask(v, w)
        for j, x in enumerate(v.offers):
            ing = ingredients.get(x)
            if ing is not None and not any(s.kind == "trade" and s.ref == v.villager for s in ing.supplies):
                yield Problem(f"{w}.offers[{j}]", "not_offered_by")
        for k, r in v.on_outcome.items():
            for field, owed in (("hands_over", r.hands_over), ("works", r.works)):
                if owed is not None and v.due_in_days is None:
                    yield Problem(f"{w}.on_outcome.{k}.{field}", "owes_without_due")
            if r.promised and not r.owes_work:
                yield Problem(f"{w}.on_outcome.{k}.promised", "promised_without_hands_over")
            if (r.works is None) != (r.asker is None):
                yield Problem(f"{w}.on_outcome.{k}.asker", "asker_without_works" if r.works is None else "works_without_asker")


def _recipes(content: Content) -> Iterator[Problem]:
    kept = {x.id for x in content.ingredients if x.kept}
    for i, r in enumerate(content.recipes):
        if r.unchanged is None and any(x in kept for x, _ in r.inputs):
            yield Problem(f"recipes[{i}].unchanged", "missing_unchanged")


def _cases(content: Content, cases: Mapping[str, Case]) -> Iterator[Problem]:
    rings = {r.id for r in content.rings}
    for case_id, case in cases.items():
        yield from (Problem(f"cases.{case_id}.features[{i}].ring", "unknown_id")
                    for i, f in enumerate(case.features) if f.ring is not None and f.ring not in rings)
        verdict = check_case(case)
        if not verdict.ok:
            yield Problem(f"cases.{case_id}", "case_fails", verdict.failures)


def _assessor(content: Content, calendar: Calendar) -> Iterator[Problem]:
    law = content.assessor
    if law is None:
        return
    if not any(e.id == law.visits_on for e in calendar.events):
        yield Problem("assessor.visits_on", "unknown_id")
    scenes, stages, lines = {s.id for s in content.scenes}, {s.id for s in law.stages}, {x.id for x in content.lines}
    named = [(f"assessor.stages[{i}].scene", s.scene) for i, s in enumerate(law.stages)]
    yield from (Problem(where, "unknown_id") for where, scene in [*named, ("assessor.warning", law.warning), ("assessor.call", law.call)]
                if scene is not None and scene not in scenes)
    for i, sign in enumerate(law.signs):
        refs = (("from", sign.start, stages), ("line", sign.line, lines), ("instead_of", sign.instead_of, lines))
        yield from (Problem(f"assessor.signs[{i}].{k}", "unknown_id") for k, v, known in refs if v is not None and v not in known)


def _figure(content: Content) -> Iterator[Problem]:
    figure = content.figure
    if figure is not None:
        lines = {x.id for x in content.lines}
        yield from (Problem(f"figure.{field}", "unknown_id") for field in ("passing", "jar") if getattr(figure, field) not in lines)


def _idle(content: Content, calendar: Calendar) -> Iterator[Problem]:
    idle = content.idle
    if idle is None:
        return
    lines, seasons = {x.id for x in content.lines}, {s.id for s in calendar.seasons}
    for i, v in enumerate(idle.vignettes):
        if v.line not in lines:
            yield Problem(f"idle.vignettes[{i}].line", "unknown_id")
        if v.season is not None and v.season not in seasons:
            yield Problem(f"idle.vignettes[{i}].season", "unknown_id")
    for kind, vignettes in (("warm", idle.warm), ("once", idle.once)):
        yield from (Problem(f"idle.{kind}[{i}].line", "unknown_id") for i, v in enumerate(vignettes) if v.line not in lines)
    for season in sorted(seasons) if seasons else [None]:
        yield from (Problem(f"idle.{'off' if off else 'plain'}.{season}", "empty_pool") for off in (False, True)
                    if not idle.pool(off, season))
        first = idle.held(season, 1)
        yield from (Problem(f"idle.plain.{season}.before{first}", "empty_pool")
                    for _ in (0,) if first is not None and not idle.pool(False, season, 1))


def _shelves(content: Content) -> Iterator[Problem]:
    lines = {x.id for x in content.lines}
    yield from (Problem(f"shelves[{i}].clue[{k}]", "unknown_id") for i, s in enumerate(content.shelves)
                for k, x in enumerate(s.clue) if x not in lines)


def check_terms(content: Content) -> Iterator[Problem]:
    """Every problem with terms: each reply's in visit order, then each grimoire entry keyed on one."""
    lines = {x.id for x in content.lines}
    ingredients = {x.id for x in content.ingredients}
    patrons = {v.id for v in content.villagers if v.role == "patron"}
    kinds = {t.id: t.kind for v in content.visits for r in v.on_outcome.values() for t in r.terms}
    seen: dict[str, set[Term]] = {}
    for t in (t for v in content.visits for r in v.on_outcome.values() for t in r.terms):
        seen.setdefault(t.id, set()).add(t)
    keyed = Counter(e.learned.term for e in content.grimoire.entries if isinstance(e.learned, Paid))
    for i, v in enumerate(content.visits):
        for k, r in v.on_outcome.items():
            w = f"visits[{i}].on_outcome.{k}.terms"
            if r.terms and not r.at_night:
                yield Problem(w, "terms_without_night_work")
            if r.terms and v.villager not in patrons:
                yield Problem(w, "not_patron")
            for j, t in enumerate(r.terms):
                if t.line not in lines:
                    yield Problem(f"{w}[{j}].line", "unknown_id")
                if len(seen[t.id]) > 1:
                    yield Problem(f"{w}[{j}].id", "duplicate_id")
                yield from (Problem(f"{w}[{j}].brings.{x}", "unknown_id") for x, _ in t.brings if x not in ingredients)
                if t.kind == "secret" and keyed[t.id] != 1:
                    yield Problem(f"{w}[{j}]", "secret_without_entry")
                yield from (Problem(f"{w}[{j}].trust[{n}]", "unknown_state") for n, b in enumerate(t.trust) if b not in BANDS)
                if t.trust and t.kind == "nothing":
                    yield Problem(f"{w}[{j}].trust", "bad_value")
    for i, e in enumerate(content.grimoire.entries):
        if isinstance(e.learned, Paid) and kinds.get(e.learned.term) != "secret":
            yield Problem(f"grimoire.entries[{i}].learned.paid", "unknown_id" if e.learned.term not in kinds else "not_secret")


def check_content(content: Content, calendar: Calendar, cases: Mapping[str, Case]) -> tuple[Problem, ...]:
    """Every problem across kinds, in check order (references, speech, visits, recipes, cases, placement, the
    Assessor, Ebba's figure, idle, customers, shelves, riding, supply, sourcing, terms, exits, returns, arrivals, the days-passed fragments); empty
    means sound."""
    return (*_refs(content, calendar, cases), *_speech(content), *_visits(content, cases),
            *_recipes(content), *_cases(content, cases), *check_placement(content), *check_quiet_thursday(content, calendar), *_assessor(content, calendar), *_figure(content), *_idle(content, calendar), *check_customers(content, calendar, cases), *_shelves(content),
            *check_riding(content), *check_supply(content, calendar), *check_sourcing(content, calendar), *check_terms(content),
            *check_exits(content), *check_returns(content), *check_arrivals(content), *check_days_passed(content, calendar), *check_speaker_news(content),
            *check_years_marks(content))
