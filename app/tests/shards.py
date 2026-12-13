"""The pull request's `tests` job is dealt over shards (`.github/workflows/ci.yml`, docs/engineering/writing-code.md
"Scope and test budget"). NAMED lists the directories each named shard runs, dealt by measured time; the last shard,
REST, runs everything they don't (an `--ignore` per named directory), so a new test directory lands in it without anyone
editing a list.

    python -m tests.shards args <shard>   the pytest arguments of one shard
    python -m tests.shards cover          fail unless the shards together collect exactly what one run collects

`cover` is the `tests-cover` job: a test id missing from every shard, or in two, goes red."""
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Mapping

NAMED: dict[str, list[str]] = {
    "sim": ["sim_contract", "limits_contract"],
    "content": ["snapshot_contract", "content"],
    "branch": ["branch_contract", "api_counter_contract", "ending_contract", "db", "tools"],
}
REST = "rest"
Collect = Callable[[list[str]], list[str]]


def shard_args() -> dict[str, list[str]]:
    named = {name: [f"tests/{d}" for d in dirs] for name, dirs in NAMED.items()}
    ignored = [f"--ignore=tests/{d}" for dirs in NAMED.values() for d in dirs]
    return {**named, REST: ["tests", *ignored]}


def collect_ids(args: list[str]) -> list[str]:
    """Every test id `pytest` collects for `args`; a collection error is an error here, never a short list."""
    run = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", *args],
                         capture_output=True, text=True, check=False)
    if run.returncode != 0:
        raise SystemExit(f"collecting {args} failed ({run.returncode}):\n{run.stdout[-2000:]}{run.stderr[-2000:]}")
    return [line for line in run.stdout.splitlines() if "::" in line]


def problems(shards: Mapping[str, list[str]], collect: Collect) -> list[str]:
    """What is wrong with `shards` (name to pytest arguments) against one unsharded collection."""
    whole = Counter(collect([]))
    if not whole:
        return ["the unsharded collection found no tests"]
    held = Counter(i for args in shards.values() for i in collect(args))
    gap, overlap = sorted(whole.keys() - held.keys()), sorted(i for i, n in held.items() if n > 1)
    extra = sorted(held.keys() - whole.keys())
    found = [f"in no shard ({len(gap)}): {gap[:5]}"] if gap else []
    found += [f"in more than one shard ({len(overlap)}): {overlap[:5]}"] if overlap else []
    found += [f"in a shard but not in the whole run ({len(extra)}): {extra[:5]}"] if extra else []
    return found


def main(argv: list[str]) -> int:
    shards = shard_args()
    if len(argv) == 2 and argv[0] == "args" and argv[1] in shards:
        print(" ".join(shards[argv[1]]))
        return 0
    if argv == ["cover"]:
        found = problems(shards, collect_ids)
        print("\n".join(found) if found else f"ok: {len(shards)} shards cover the suite exactly once")
        return 1 if found else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
