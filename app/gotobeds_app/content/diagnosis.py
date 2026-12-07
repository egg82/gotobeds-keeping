"""The diagnosis minigame's case as the engine's `Diagnosis`: the only place the two meet."""

from collections.abc import Mapping
from dataclasses import dataclass

from ..engine import Refused
from ..minigames import diagnosis as minigame


@dataclass(frozen=True)
class CaseDiagnosis:
    case: minigame.Case

    def serve(self, condition: str, remedy: str) -> str:
        """The `outcome` id of the remedy committed for the condition. The minigame's refusal codes pass through as the
        engine's; `fizzled` is refused too, so a bad pairing gives nothing and costs nothing."""
        try:
            plan = minigame.pick_remedy(self.case, minigame.pick_condition(self.case, minigame.Plan(), condition), remedy)
            result = minigame.commit(self.case, plan)
        except minigame.Refused as refused:
            raise Refused(refused.reason) from None
        if result.kind == "fizzled":
            raise Refused("fizzled")
        return self.case.remedy(result.remedy).outcome

    def outcomes(self) -> Mapping[str, str]:
        return {r.id: r.outcome for r in self.case.remedies}

    def name(self, remedy: str) -> str | None:
        return next((r.name for r in self.case.remedies if r.id == remedy), None)

    def treats_one(self, outcome: str) -> bool:
        return all(sum(r.id in ids for ids in self.case.treats.values()) == 1
                   for r in self.case.remedies if r.outcome == outcome)
