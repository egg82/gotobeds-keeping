"""Work accepted at the counter can be finished alone (docs/decisions/principles.md, "Every shown number comes true"): at
each acceptance the state is forked, and the fork must finish that commission by its due day.

- A commission is accepted by the command after which its ledger entry is promised and was not before (a `Serve` or a
  `Choose`). One handed over at once never sits on the ledger, so it is already finished.
- The fork (`fork.py`) keeps everything the game forces: placed beats, story nights, Assessor seals, skips, the calendar,
  the hours already spent, the rings on the wall and the unserved commissions `Next` left on the ledger. It drops only
  the player's other promises, the ones held at acceptance, and takes none later: it never serves, chooses or declines.
- It searches every tool that bears on the commission: its own work, every sourcing and trade that brings what the work
  needs or the remedy one wants in payment (taking every one offered), the counter's beat let go, the slot ended, and
  every wait that lands by the due day. A path is found when the commission is set aside or concluded with a result.
  A state that provably cannot finish is never expanded (`prune.py`): the remedy is not held or known by heart, and no day
  through the due day has both counter time and the book home.
- A fork with no path, its search spent, is a `WORK_GUARANTEED` failure naming what was never held and where its
  sources were refused (`cause.py`); a search that runs past `BUDGET` states fails too, as undecided. A fork cut short
  by the ending being fixed is not a failure: from then the ledger holds. One failure is forgiven and counted
  (`exempt.py`): a book absence decided after the acceptance overlaps the window and is the only thing in the way.

`accepted(before, after, library, world)` is the check, with its forgiven count (`check_accepted` is its violations); `play(..., forks=True)` runs it on every checked step.
"""

from .check import BUDGET, Checked, accepted, check_accepted

__all__ = ["BUDGET", "Checked", "accepted", "check_accepted"]
