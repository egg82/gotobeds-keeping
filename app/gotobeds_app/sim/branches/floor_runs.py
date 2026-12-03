"""The route floor's runs (`floor.py`): each route's run, and each with one visit let go, played once and kept, in the
order the floor first asked for them. `warm` plays runs ahead across the workers; a run played ahead is set aside until
the floor asks for it, so the kept runs, and what reads them, are the ones a floor playing one run at a time keeps."""

from gotobeds_app.content import Library

from ..run import Run, play
from .pool import Forked
from .routes import Route, missing, route_player

Key = tuple[str, str | None]
"""A route as `to:name`, and the visit let go, or None."""
Request = tuple[Route, str | None]


def key_of(route: Route, beat: str | None) -> Key:
    return (f"{route.to}:{route.name}", beat)


def _play(library: Library, job: tuple[Route, str | None, str | None, int, bool]) -> Run:
    route, beat, kind, day, checked = job
    played = route if beat is None or kind is None else missing(route, beat, kind)
    return play(library, 1, f"route:{route.to}:{route.name}:{beat or '-'}", day, using=route_player(played), checked=checked)


class Runs:
    def __init__(self, library: Library, day: int | None, checked: bool = True, pool: Forked | None = None) -> None:
        self.library, self.world, self.checked = library, library.world(), checked
        self.pool = pool if pool is not None else Forked(library)
        self.kinds = {v.id: v.kind for v in self.world.content.visits}
        self.day = day if day is not None else (self.world.content.endings.day if self.world.content.endings else 0) + 1
        self.kept: dict[Key, Run] = {}
        self.ahead: dict[Key, Run] = {}

    def _job(self, route: Route, beat: str | None) -> tuple[Route, str | None, str | None, int, bool]:
        return route, beat, None if beat is None else self.kinds[beat], self.day, self.checked

    def run(self, route: Route, beat: str | None) -> Run:
        key = key_of(route, beat)
        if key not in self.kept:
            self.kept[key] = self.ahead.pop(key) if key in self.ahead else _play(self.library, self._job(route, beat))
        return self.kept[key]

    def peek(self, route: Route, beat: str | None) -> Run:
        """The run of `route` with `beat` let go, which `warm` has played or the floor has kept; it keeps nothing."""
        key = key_of(route, beat)
        return self.kept[key] if key in self.kept else self.ahead[key]

    def warm(self, requests: list[Request]) -> None:
        """Play the runs of `requests` not yet played, across the pool, and set them aside."""
        todo = {key_of(r, b): (r, b) for r, b in requests if key_of(r, b) not in self.kept and key_of(r, b) not in self.ahead}
        played = self.pool.map(_play, [self._job(r, b) for r, b in todo.values()])
        self.ahead.update(zip(todo, played, strict=True))
