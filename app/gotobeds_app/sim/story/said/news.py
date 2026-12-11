"""The news the ordinary customers say, per season: a readout, never a failure (docs/decisions/counter.md,
"The front room's ordinary customers"). Every news line is said at most once a save, so a customer with no unsaid candidate
says none: silences per season is the figure that says whether the lines are enough, and repeats must be 0."""

from dataclasses import dataclass, field

from gotobeds_app.engine import State, World, counter, is_customer, news_line


@dataclass
class News:
    said: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Per season, the news line each customer with candidates said on reaching the counter, in order."""
    silent: dict[str, int] = field(default_factory=dict[str, int])
    """Per season, the customers with candidates who had none unsaid and said no news."""
    reached: set[tuple[int, str]] = field(default_factory=set[tuple[int, str]])
    """The (day, visit) arrivals counted, so each is counted once."""

    def reach(self, state: State, world: World) -> None:
        at = counter(state, world)
        if at is None or (state.day, at) in self.reached or not is_customer(world, at):
            return
        visit = world.content.visit_by_id[at]
        if not visit.news:
            return
        self.reached.add((state.day, at))
        season = world.calendar.facts(state.day).season or "-"
        line = news_line(state, world, visit)
        if line is None:
            self.silent[season] = self.silent.get(season, 0) + 1
        else:
            self.said.setdefault(season, []).append(line)

    def per_season(self) -> dict[str, tuple[int, int, int]]:
        """Per season, (news lines said, customers who said none, news lines said that the run had said before)."""
        seen: set[str] = set()
        out: dict[str, tuple[int, int, int]] = {}
        for season in sorted({*self.said, *self.silent}):
            lines = self.said.get(season, [])
            repeats = 0
            for line in lines:
                repeats += line in seen
                seen.add(line)
            out[season] = (len(lines), self.silent.get(season, 0), repeats)
        return out
