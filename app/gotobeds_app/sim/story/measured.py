"""The minutes real play measured for each kind of command, kept apart from the readout's model prices (`readout.MINUTES`).

Source (reproduced by `tools/measure_play.py`): the API's `save.command` log lines (`kind`, `seconds_since`: the gap before the command, nothing about the player),
read from the near site's Loki for 2026-11-30 to 2026-12-03. Gaps over 900 s are dropped as time away, as
`tools/play_minutes.py` drops them. A line carries `beat`, the readout's kind (`engine.beat_kind`), Nexts included; a line from before `beat`
was logged has only the wire kind, mapped onto the readout's kinds as `engine.BEAT_KINDS` does for every command but
Next, whose kind (scene, let go, closes terms) it does not say, so those Nexts stay unmeasured. The figures below read
only lines from before `beat`. A kind needs
`MIN_N` commands to be priced here; it is priced at its median, with the quartiles (inclusive method) beside it."""

from dataclasses import dataclass

MIN_N = 5

SAMPLE_LIMIT = ("two players, mostly days 1 and 2 where cases are smallest, so measured minutes understate later play; "
                "read the 10 to 14 hour band on hours_model until measured play covers more than the first week")


@dataclass(frozen=True)
class Measured:
    median: float
    """Minutes a command of the kind took."""
    q1: float
    q3: float
    n: int
    """The commands the figures are taken over."""


MEASURED: dict[str, Measured] = {
    "serve": Measured(0.77, 0.65, 1.12, 24),
    "end_slot": Measured(0.11, 0.06, 0.20, 18),
    "introduce": Measured(0.26, 0.22, 0.32, 15),
    "make": Measured(0.51, 0.06, 0.74, 8),
    "wait": Measured(0.24, 0.22, 2.76, 6),
    "trade": Measured(0.42, 0.32, 0.89, 5),
}
"""One price covers both kinds the readout splits for a serve (at a customer's counter, at a story visit)."""
