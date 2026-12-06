"""The browser render checks (app/client/render/) are dealt over CI's `render` legs, and every check runs in exactly one.
A script no leg runs, or two legs both run, goes red here; a leg in ci.yml with no `test:render:<leg>` script, or a script
no leg runs, does too. Helpers a check imports are not checks."""
import json
import re
from pathlib import Path

import yaml

CLIENT = Path(__file__).resolve().parents[2] / "client"
CI = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"
SCRIPT = re.compile(r"node render/([\w/-]+\.mjs)")
IMPORT = re.compile(r"from '(\.\.?/[\w/.-]+\.mjs)'")


def legs() -> dict[str, list[str]]:
    scripts: dict[str, str] = json.loads((CLIENT / "package.json").read_text())["scripts"]
    return {name.removeprefix("test:render:"): SCRIPT.findall(cmd) for name, cmd in scripts.items()
            if name.startswith("test:render:") and name != "test:render:layout"}


def checks() -> set[str]:
    render = CLIENT / "render"
    files = {p: p.read_text() for p in render.rglob("*.mjs")}
    imported = {(p.parent / i).resolve() for p, text in files.items() for i in IMPORT.findall(text)}
    return {p.relative_to(render).as_posix() for p in files if p.resolve() not in imported}


def problems(by_leg: dict[str, list[str]], found: set[str]) -> list[str]:
    run = [name for names in by_leg.values() for name in names]
    return [f"{name}: run by {run.count(name)} legs" for name in sorted(found | set(run)) if run.count(name) != 1]


def test_every_render_check_runs_in_exactly_one_leg():
    assert checks(), "no render checks found"
    assert problems(legs(), checks()) == []


def test_the_legs_in_ci_are_the_legs_the_scripts_name():
    jobs = yaml.safe_load(CI.read_text())["jobs"]
    assert sorted(jobs["render"]["strategy"]["matrix"]["part"]) == sorted(legs())


def test_a_check_in_no_leg_and_one_in_two_legs_go_red():
    found = {"a.mjs", "b.mjs", "c.mjs"}
    assert problems({"x": ["a.mjs"], "y": ["b.mjs"]}, found) == ["c.mjs: run by 0 legs"]
    assert problems({"x": ["a.mjs", "b.mjs"], "y": ["b.mjs", "c.mjs"]}, found) == ["b.mjs: run by 2 legs"]
