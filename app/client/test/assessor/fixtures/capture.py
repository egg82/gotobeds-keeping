"""Captures the API's real Assessor views for the page's tests: python client/test/assessor/fixtures/capture.py, from
app/. No play reaches his later stages in the shipped content yet, so each state is the shipped world's state with
keepings recorded on chosen nights, and each file is `assessor_view` (or `counter_view`) as the API serialises it.
Run again after the contract changes."""
import json
import sys
from dataclasses import replace
from pathlib import Path

OUT = Path(__file__).resolve().parent


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    from gotobeds_app import engine
    from gotobeds_app.api.views.assessor import assessor_view
    from gotobeds_app.content import load_content

    world = load_content().world()
    start = engine.State(seed=1, day=1, slot=engine.Slot.MORNING, hours_left=4, turn=0)
    four = replace(start, workings=tuple((d, "keeping") for d in (2, 8, 15, 22)))
    states = {
        # Friday after the seal: sealed till Tuesday, the book away, next Thursday hanging on Saturday's chalk.
        "sealed": replace(four, day=33),
        # The Wednesday before: Wat trusts you, and tomorrow's visit is known.
        "warned": replace(four, day=31, trust=(("wat", engine.BOND),)),
        # Two weeks stuck, before the second Saturday: nothing yet, and what a stuck mark would bring.
        "climbing": replace(start, day=12, workings=((2, "keeping"), (8, "keeping"))),
        # Cobb's April count day, which Wat's third visit makes a played day, with Gran not kept: the count on the plaque.
        "counted": replace(start, day=81, results=(("bryony_keep_gran", "left"), ("agnes_walks_home", "seen"))),
    }
    for name, state in states.items():
        view = assessor_view(state, world)
        assert view is not None
        (OUT / f"{name}.json").write_text(json.dumps(view.model_dump(mode="json"), indent=1, ensure_ascii=False) + "\n")
        print("wrote", name)


if __name__ == "__main__":
    main()
