"""Writes grid_cases.json: the case views the grid-words render check walks, as the case route builds them (the same models, from
the shipped content, so no server is needed): python capture_grid.py <out file>, with PYTHONPATH at app/. Tom's green ache, the
case whose condition names hold the widest word ("Rheumatism") and the longest ("Indigestion"), and the one whose row names hold
the widest word ("remembers"). Run again after the cases change."""
import json, sys

from gotobeds_app.api.case_routes import CaseView, ConditionView, FeatureView, RemedyView
from gotobeds_app.content import tables_of
from gotobeds_app.services import shipped

CASES = ['ache_stiff_green', 'ache_rheumatism_harvest', 'stomach_indigestion_harvest', 'abner_maud_yesterday']
tables = tables_of(shipped().cases)
out = {}
for id in CASES:
    t = tables[id]
    assert all(f.ring is None and f.family is None for f in t.features), id
    out[id] = CaseView(id=t.id, features=[FeatureView(id=f.id, name=f.name, ring=None, record=None) for f in t.features],
                       conditions=[ConditionView(id=c.id, name=c.name, ends=c.ends, has=dict(c.has)) for c in t.conditions],
                       remedies=[RemedyView(id=r.id, name=r.name, treats=list(r.treats)) for r in t.remedies], dilemma=t.dilemma).model_dump(mode='json')
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, indent=1)
