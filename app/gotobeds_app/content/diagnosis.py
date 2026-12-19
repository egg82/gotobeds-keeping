"""The diagnosis minigame's case as the engine's `Diagnosis`: the only place the two meet."""

from collections.abc import Mapping
from dataclasses import dataclass

from ..engine import Misread, Refused
from ..minigames import diagnosis as minigame


@dataclass(frozen=True)
class CaseDiagnosis:
    case: minigame.Case
    serious: bool = False

    @property
    def ailment(self) -> str | None:
        """The condition a serious case's truth leaves standing; None for an ordinary case."""
        return minigame.survivors(self.case, self.case.truth)[0] if self.serious else None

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

    def said(self, remedy: str) -> str | None:
        return next((r.said for r in self.case.remedies if r.id == remedy), None)

    def has_dose(self, remedy: str) -> bool:
        return not any(r.no_dose for r in self.case.remedies if r.id == remedy)

    def treats_one(self, outcome: str) -> bool:
        return all(sum(r.id in ids for ids in self.case.treats.values()) == 1
                   for r in self.case.remedies if r.outcome == outcome)

    def misread(self, condition: str) -> tuple[Misread, ...]:
        if condition not in {c.id for c in self.case.conditions}:
            return ()
        rows = {f.id: f for f in self.case.features}
        return tuple(Misread(rows[f].name, rows[f].ring, self.case.truth[f], self.case.condition(condition).has[f])
                     for f in minigame.clashes(self.case.condition(condition), self.case.truth, self.case.marked))
