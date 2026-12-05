"""Every mix reads both its patrons' terms where nothing earlier in the run has (design ruling on #258;
docs/decisions/trade.md, "Patrons pay on terms"). A job's terms are answered at its patron's next visit
(`content/terms/readers.py`), so the only terms still unanswered at the ending are a patron's last job's, the one with
no visit of theirs after it. For each mix and each of its patrons, every kind of term that last job offers is read by a
scene keyed on that mix and on the job's own result."""
from gotobeds_app.content.when_checks import last_open, placed_days
from gotobeds_app.engine import Content, Visit
from tests.ending_contract.shipped_walk import shipped_world


def _kinds(visit: Visit) -> set[str]:
    return {t.kind for r in visit.on_outcome.values() for t in r.terms}


def _last_jobs(content: Content, patron: str) -> list[Visit]:
    """`patron`'s jobs offering terms with no visit of theirs placed after the job is settled."""
    days = placed_days(content)
    jobs = [v for v in content.visits if v.villager == patron and v.id in days and _kinds(v)]
    return [v for v in jobs if not any(u.villager == patron and days.get(u.id, 0) > last_open(content, v.id, days[v.id])
                                       for u in content.visits)]


def _read(content: Content, ending: str, patron: str, job: str) -> set[str]:
    """The kinds of `patron`'s terms read by a scene keyed on `ending` and on `job`'s result."""
    out = set[str]()
    for s in content.scenes:
        found = s.when.conditions if s.when is not None else ()
        if any(c.ending == ending for c in found) and any(c.beat == job for c in found):
            out |= {x for c in found if c.terms == patron for x in c.states}
    return out


def test_every_mix_reads_the_terms_no_earlier_scene_answers():
    content = shipped_world().content
    assert content.endings is not None
    unread = list[tuple[str, str, str]]()
    seen = 0
    for mix in (e for e in content.endings.endings if e.kind == "mix"):
        for patron in mix.patrons:
            for job in _last_jobs(content, patron):
                seen += 1
                unread += [(mix.id, job.id, k) for k in _kinds(job) - _read(content, mix.id, patron, job.id)]
    assert seen and unread == []

