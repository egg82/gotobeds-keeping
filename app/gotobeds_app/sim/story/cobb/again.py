"""How far a run walks Cobb's again-lists: a readout, never a failure (docs/decisions/marsh.md, "The Assessor reads the
chalk"). A stage with an again-list plays its nth again-scene at its (n+1)th showing and the last one at every showing
after, so a showing past the end repeats words the player has already heard."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import State, World


@dataclass
class CobbAgain:
    shown: Counter[str] = field(default_factory=Counter[str])
    """Per stage with an again-list, the showings of its scene."""
    repeated: Counter[str] = field(default_factory=Counter[str])
    """Per such stage, the showings past its list: each plays the last again-scene again."""

    def record(self, before: State, after: State, world: World) -> None:
        law = world.content.assessor
        for stage in () if law is None else (s for s in law.stages if s.again):
            for row in after.results[len(before.results):]:
                if row == (stage.scene, "seen"):
                    self.shown[stage.id] += 1
                    self.repeated[stage.id] += self.shown[stage.id] > len(stage.again) + 1
