"""The committed contract the client's types are generated from (app/client/generated/openapi.json) is the one the
api serves. The other link, contract -> generated/schema.d.ts, is
app/client/gates/types-drift.mjs (`npm test`) and the `client` job in .github/workflows/ci.yml."""
import json
from pathlib import Path

from gotobeds_app.api.app import create_app

SPEC = Path(__file__).resolve().parents[2] / "client" / "generated" / "openapi.json"
REGEN = ("regenerate (in app/): python -c 'import json, pathlib; from gotobeds_app.api.app import create_app; "
         "pathlib.Path(\"client/generated/openapi.json\").write_text(json.dumps(create_app().openapi(), indent=2, "
         "ensure_ascii=False) + \"\\n\")', then in client/: npm run types")


def test_the_committed_contract_is_what_the_api_serves() -> None:
    served = create_app().openapi()
    assert "/healthz" in served["paths"]  # control: the routes are in what is compared
    assert SPEC.exists(), REGEN
    assert json.loads(SPEC.read_text()) == served, REGEN


def test_a_drifted_contract_is_caught() -> None:
    served = create_app().openapi()
    drifted = json.loads(SPEC.read_text())
    drifted["paths"]["/healthz"]["get"]["summary"] = "changed"
    assert drifted != served
