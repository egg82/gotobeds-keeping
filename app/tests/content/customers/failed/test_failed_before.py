"""A later copy of a pool visit that asks by name for the remedy an earlier copy of its family already failed on says
so, as its first news candidate (docs/decisions/counter.md, "The front room's ordinary customers", the news rule)."""
from dataclasses import replace

from gotobeds_app.engine import Content, News, State, Visit, World, new_game
from gotobeds_app.engine.counter.customers import family
from gotobeds_app.engine.counter.news import candidates, news_line
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
CONTENT = WORLD.content
POOL = CONTENT.customers
assert POOL is not None
SEASONS = ("winter", "thaw", "green", "harvest")
TOM_BACKS = {"tom_ache_stiff_green": ("tom_ache_stiff",), "tom_ache_stiff_harvest": ("tom_ache_stiff", "tom_ache_stiff_green")}
"""Tom's three backs share no family (each opens on its own request line), so they are named here, not derived."""
AMOS_UNSURE = "he can't tell whether he came before, or it is another tooth: he doesn't say he knows"
SKIPPED = {v: AMOS_UNSURE for v in (*(f"amos_ache_{a}_{s}" for a in ("rheumatism", "stiff", "sprain") for s in ("green", "harvest")),
                                     "amos_tooth_abscess_green", "amos_tooth_abscess_harvest")}
"""The later copies that carry no line, each with the reason beside it: a new copy can't go without one unnoticed."""


def _span(seasons: tuple[str, ...] | None) -> tuple[int, int]:
    assert seasons
    at = [SEASONS.index(s) for s in seasons]
    return min(at), max(at)


def _asked(content: Content, visit: Visit) -> list[tuple[str, str]]:
    """(outcome, remedy name) of each reply that gives what the visit asks for by name."""
    names = {r.outcome: r.name for r in LIB.cases[visit.case or ""].remedies}
    return [(o, names[o]) for o, r in visit.on_outcome.items() if r.meets == "request"]


def failed_earlier(content: Content) -> dict[str, dict[str, tuple[str, ...]]]:
    """For each later pool copy that asks for a wrong remedy: the earlier copies of its family (Tom's, by hand) whose
    reply holding the same remedy is wrong too, with that outcome."""
    assert content.customers is not None
    entries = [(content.visit_by_id[c.visit], c) for c in content.customers.pool if c.seasons]
    out: dict[str, dict[str, tuple[str, ...]]] = {}
    for v, c in entries:
        for _, name in _asked(content, v):
            for x, d in entries:
                if _span(d.seasons)[1] >= _span(c.seasons)[0]:
                    continue
                kin = x.id in TOM_BACKS.get(v.id, ()) or family(content, x.id) == family(content, v.id)
                same = tuple(p for p, n in _asked(content, x) if n == name)
                if kin and same:
                    out.setdefault(v.id, {})[x.id] = same
    return out


def says_it(content: Content, visit_id: str, earlier: dict[str, tuple[str, ...]]) -> bool:
    """Each earlier copy's failing outcome is a `when` on one of the visit's own news entries tagged `first` (one entry for
    one earlier copy, two for two)."""
    first = [n for n in content.visit_by_id[visit_id].news if n.tag == "first" and n.when is not None]
    held = {(c.beat, s) for n in first if n.when for c in n.when.conditions if c.beat is not None for s in c.states}
    return all((x, p) in held for x, ps in earlier.items() for p in ps)


def lacking(content: Content) -> list[str]:
    return [v for v, earlier in failed_earlier(content).items() if v not in SKIPPED and not says_it(content, v, earlier)]


def stale(content: Content, skipped: dict[str, str] = SKIPPED) -> list[str]:
    """A skip that names no later copy now, or a copy that says the line though skipped."""
    derived = failed_earlier(content)
    return [v for v in skipped if v not in derived or says_it(content, v, derived[v])]


def test_there_are_later_copies_to_check() -> None:
    assert len(failed_earlier(CONTENT)) >= 55


def test_the_skipped_copies_are_those_that_exist_and_say_nothing() -> None:
    assert len(SKIPPED) == 8
    assert stale(CONTENT) == []


def test_a_skip_that_names_no_copy_is_caught() -> None:
    assert stale(CONTENT, {**SKIPPED, "amos_ache_stiff_gone": AMOS_UNSURE}) == ["amos_ache_stiff_gone"]
    assert stale(CONTENT, {**SKIPPED, "hob_cough_chesty_green": AMOS_UNSURE}) == ["hob_cough_chesty_green"]


def test_an_unlisted_copy_without_a_line_is_caught() -> None:
    victim = CONTENT.visit_by_id["amos_hands_chapped_green"]
    assert lacking(_with(replace(victim, news=tuple(n for n in victim.news if n.tag != "first")))) == [victim.id]


def test_every_later_copy_of_a_failed_remedy_says_it_knows() -> None:
    assert lacking(CONTENT) == []


def _with(visit: Visit) -> Content:
    return replace(CONTENT, visits=tuple(visit if v.id == visit.id else v for v in CONTENT.visits))


def test_a_later_copy_without_its_line_is_caught() -> None:
    victim = CONTENT.visit_by_id["hob_cough_chesty_green"]
    bare = replace(victim, news=victim.news[1:])
    planted = _with(bare)
    assert lacking(planted) == [victim.id]


def test_a_harvest_copy_with_two_earlier_copies_is_caught_when_either_entry_is_missing() -> None:
    victim = CONTENT.visit_by_id["hob_cough_chesty_harvest"]
    for keep in (victim.news[1:], (victim.news[0], *victim.news[2:])):
        planted = _with(replace(victim, news=keep))
        assert lacking(planted) == [victim.id]


HOBS_OWN = tuple(("elsewhere", n.line, 1) for v in CONTENT.villagers if v.id == "hob" for n in v.news)
"""A villager's own news comes first, so a state that shows the visit's candidates has all of those said."""


def _at(world: World, results: tuple[tuple[str, str], ...], said: tuple[tuple[str, str, int], ...] = ()) -> State:
    return replace(new_game(1, world), results=results, said=(*HOBS_OWN, *said))


def test_the_line_is_said_only_while_the_earlier_copy_ended_in_the_failing_outcome() -> None:
    green, line = CONTENT.visit_by_id["hob_cough_chesty_green"], "hob_failed_before"
    assert news_line(_at(WORLD, (("hob_cough_chesty", "gave_elder_rob"),)), WORLD, green) == line
    for other in ("gave_horehound", "gave_coltsfoot"):
        assert news_line(_at(WORLD, (("hob_cough_chesty", other),)), WORLD, green) == "hob_cough_chesty_news"
    assert news_line(_at(WORLD, ()), WORLD, green) == "hob_cough_chesty_news"


def test_a_line_already_said_gives_way_to_the_visits_own_news() -> None:
    green = CONTENT.visit_by_id["hob_cough_chesty_green"]
    state = _at(WORLD, (("hob_cough_chesty", "gave_elder_rob"),), (("elsewhere", "hob_failed_before", 1),))
    assert news_line(state, WORLD, green) == "hob_cough_chesty_news"


def test_a_harvest_copy_says_its_line_for_either_earlier_copy_and_never_for_neither() -> None:
    harvest, line = CONTENT.visit_by_id["hob_cough_chesty_harvest"], "hob_failed_before_2"
    for results in ((("hob_cough_chesty", "gave_elder_rob"),), (("hob_cough_chesty_green", "gave_elder_rob"),),
                    (("hob_cough_chesty", "gave_elder_rob"), ("hob_cough_chesty_green", "gave_elder_rob")),
                    (("hob_cough_chesty", "gave_elder_rob"), ("hob_cough_chesty_green", "gave_horehound"))):
        assert news_line(_at(WORLD, results), WORLD, harvest) == line
    assert news_line(_at(WORLD, (("hob_cough_chesty", "gave_horehound"),)), WORLD, harvest) == "hob_cough_chesty_news"


def _hob_with(own: tuple[News, ...]) -> tuple[World, Visit]:
    villagers = tuple(replace(v, news=own) if v.id == "hob" else v for v in CONTENT.villagers)
    return replace(WORLD, content=replace(CONTENT, villagers=villagers)), CONTENT.visit_by_id["hob_cough_chesty_green"]


def test_the_failed_line_follows_the_last_premise_line_and_keeps_the_villagers_order_before_it() -> None:
    world, green = _hob_with((News("plain", None, "ordinary"), News("setup", None, "premise"), News("after", None, "ordinary")))
    assert [n.line for n in candidates(world, green)][:3] == ["plain", "setup", "hob_failed_before"]
    assert [n.line for n in candidates(world, green)][3] == "after"


def test_a_villager_with_no_premise_line_hears_the_failed_line_first() -> None:
    world, green = _hob_with((News("plain", None, "ordinary"), News("other", None, "thread")))
    assert [n.line for n in candidates(world, green)][:3] == ["hob_failed_before", "plain", "other"]
