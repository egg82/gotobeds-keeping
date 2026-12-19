"""Captures the case views the grid-words render check walks: python client/test/diagnosis/fixtures/capture.py <test dir>, from
app/, into <test dir>/diagnosis/fixtures/grid_cases.json. Each is built from the shipped content with the case route's own models:
Tom's green ache, the case whose condition names hold the widest word ("Rheumatism") and the longest ("Indigestion"), and the one
whose row names hold the widest word ("remembers"). Run again after the cases change."""
import json
import sys
from pathlib import Path

SEED = 1  # every capture names one; a case's table does not read it
CASES = ("ache_stiff_green", "ache_rheumatism_harvest", "stomach_indigestion_harvest", "abner_maud_yesterday")


def main(out: Path) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    from gotobeds_app.api.case_routes import CaseView, ConditionView, FeatureView, RemedyView
    from gotobeds_app.content import tables_of
    from gotobeds_app.services import shipped

    tables = tables_of(shipped().cases)
    views = {}
    for case in CASES:
        t = tables[case]
        assert all(f.ring is None and f.family is None for f in t.features), case
        view = CaseView(id=t.id, features=[FeatureView(id=f.id, name=f.name, ring=None, record=None) for f in t.features],
                        conditions=[ConditionView(id=c.id, name=c.name, ends=c.ends, has=dict(c.has)) for c in t.conditions],
                        remedies=[RemedyView(id=r.id, name=r.name, treats=list(r.treats)) for r in t.remedies], dilemma=t.dilemma)
        views[case] = view.model_dump(mode="json")
    (out / "diagnosis" / "fixtures" / "grid_cases.json").write_text(json.dumps(views, indent=1, ensure_ascii=False) + "\n")
    print("wrote grid_cases")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
