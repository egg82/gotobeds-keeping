"""Visits and scenes played from content (docs/systems.md, "Day and slots"; docs/decisions.md, "Every played day is
worth playing"): the beats a played day places in each slot come to the counter one at a time, in data order.

The beats of a slot are `PlayedDay.beats[slot]` for the played day whose `day` is the state's day; a day that is not
played has no beats in any slot. `State.beat` counts the current slot's beats behind the player and is 0 on entering
any slot. The beat at the counter is the next one; once all are behind, the counter is empty.

Commands (refusals checked in the order listed; a refusal changes nothing):

- `Next()`: the beat at the counter goes without the player acting. A diagnosis visit opens a commission on the ledger,
  `Open(visit, due)` with `due` = today + `due_in_days`, or, with no `due_in_days`, records `"left"`; a trade visit
  records `"left"`; a scene records `"seen"`. Costs no hours. Refused `nothing_here` when the counter is empty.
- `Serve(visit, condition, remedy)`: commits a diagnosis, `world.cases[visit.case].serve(condition, remedy)`, for
  `visit`, which is the diagnosis visit at the counter or an open commission. Records the returned `outcome` id as
  the result (cured or worsened alike; the visit's `on_outcome` says what it means),
  removes the commission from the ledger, and, if it was at the counter, puts the beat behind the player. Free:
  handing over costs no hours. Refused: `not_here` (the visit is neither at the counter as a diagnosis visit nor open
  on the ledger), the minigame's own code for a bad step (`unknown_condition`, `unknown_remedy`), `fizzled` (the
  grimoire does not list that remedy for that condition: nothing is given and the player may try again).
- `Trade(visit)`: takes the trade the trade visit at the counter offers. Costs `TRADE_HOURS` of the slot, refused as a
  `Wait` of that many hours would be (`slot_closed`, `not_enough_hours`); records `"traded"` and puts the beat behind
  the player. Refused `not_here` first when `visit` is not the trade visit at the counter.
- `EndSlot()`: every beat still ahead in the slot goes as by `Next()`, in order, then the next slot is entered.
- `WaitFor(target)`: the beats ahead today go as by `Next()`. Refused `played_day_between` (after the calendar's own
  refusals) when a played day falls after today and before the arrival day: a wait never passes a day the story fills.

Deadlines: a commission is servable through the end of its `due` day. When a day is entered (by `EndSlot` from the
night or by `WaitFor`), every commission whose `due` is before that day leaves the ledger, recording `"none"`, in
ledger order. `preview_wait`'s `due` lists `Due(day=due, kind="commission", ref=visit)` for each open commission
whose `due` falls on the days the wait passes, in day then ledger order.

`counter(state, world)` is the id of the beat at the counter, or None. `results` and `ledger` on `State` are the
record content keys consequences on later; nothing here reads a beat's text.
"""

from .state import State
from .world import World

TRADE_HOURS = 1
"""Hours a trade takes: a tuning placeholder, not yet playtested."""


def counter(state: State, world: World) -> str | None:
    """The id of the beat at the counter (a visit or scene id), or None when the slot's beats are all behind."""
    raise NotImplementedError
