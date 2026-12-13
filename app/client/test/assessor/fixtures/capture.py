"""Captures the API's real Assessor views for the page's tests: python client/test/assessor/fixtures/capture.py <test
dir>, from app/, into <test dir>/assessor/fixtures. No play reaches his later stages in the shipped content yet, so each
state is the shipped world's state with keepings recorded on chosen nights, and each file is `assessor_view` (or `counter_view`) as the API serialises it.
Run again after the contract changes."""
import json
import sys
from dataclasses import replace
from pathlib import Path

SEED = 1


def main(out: Path) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    from gotobeds_app import engine
    from gotobeds_app.api.views.assessor import assessor_view
    from gotobeds_app.content import load_content

    world = load_content().world()
    # Played past day 4, where Cobb is introduced: his name is shown, not "The inspector".
    start = engine.State(seed=SEED, day=1, slot=engine.Slot.MORNING, hours_left=4, turn=0, results=(("cobb_introduced", "seen"),))
    three = replace(start, workings=tuple((d, "keeping") for d in (8, 15, 22)))
    states = {
        # Friday after the seal: sealed till Tuesday, the book away, next Thursday hanging on Saturday's chalk.
        "sealed": replace(three, day=33),
        # The Tuesday before, the last played day before the visit: Wat trusts you, and Thursday's visit is known.
        "warned": replace(three, day=30, trust=(("wat", engine.BOND),)),
        # A week worked, before its Saturday: nothing yet, and what a stuck mark would bring.
        "climbing": replace(start, day=12, workings=((8, "keeping"),)),
        # Cobb's April count day, which Wat's third visit makes a played day, with Gran not kept: the count on the plaque.
        "counted": replace(start, day=81, results=(("cobb_introduced", "seen"), ("bryony_keep_gran", "left"), ("agnes_walks_home", "seen"))),
    }
    for name, state in states.items():
        view = assessor_view(state, world)
        assert view is not None
        (out / "assessor" / "fixtures" / f"{name}.json").write_text(json.dumps(view.model_dump(mode="json"), indent=1, ensure_ascii=False) + "\n")
        print("wrote", name)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
