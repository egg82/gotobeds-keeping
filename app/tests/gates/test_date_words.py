"""A date shown to the player is worded in one place per language, so a date in a later game year says so everywhere
(`docs/decisions/principles.md`, "Every shown number comes true"): the page's `client/src/counter/facts.ts` and the
server's `engine/content/date_text.py`. Any other client source naming `day_of_month`, or server source spelling a month name
(`MONTHS`, a `%B` strftime), is a date worded inline that skips `years_ahead`. Nothing is held."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

CLIENT_HOME = "app/client/src/counter/facts.ts"
CLIENT_SOURCE = re.compile(r"day_of_month")
SERVER_HOMES = {"app/gotobeds_app/engine/content/date_text.py", "app/gotobeds_app/engine/content/book.py"}
"""`book.py` words the shopkeeper's book, whose dates are Ebba's past and carry no day number to be a year ahead."""
SERVER_SOURCE = re.compile(r"\bMONTHS\b|%B")


def inline_dates(files: dict[str, str]) -> list[str]:
    found: list[str] = []
    for path, text in files.items():
        if path.startswith("app/client/src/") and path != CLIENT_HOME and CLIENT_SOURCE.search(text):
            found.append(path)
        elif path.startswith("app/gotobeds_app/") and path.endswith(".py") and path not in SERVER_HOMES and SERVER_SOURCE.search(text):
            found.append(path)
    return found


def sources() -> dict[str, str]:
    """The hand-written client and server source, by path from the repo root."""
    found = [*(ROOT / "app/client/src").rglob("*.ts"), *(ROOT / "app/gotobeds_app").rglob("*.py")]
    return {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in found if "build" not in p.relative_to(ROOT).parts}


def test_the_gate_reads_both_homes():
    files = sources()
    assert CLIENT_HOME in files and "app/gotobeds_app/engine/content/date_text.py" in files, "the gate would pass on nothing"
    assert CLIENT_SOURCE.search(files[CLIENT_HOME]) and SERVER_SOURCE.search(files["app/gotobeds_app/engine/content/date_text.py"])


def test_no_date_is_worded_outside_its_formatter():
    found = inline_dates(sources())
    assert not found, f"a date worded outside the formatter skips `years_ahead` (use `dayText` / `day_text`): {found}"


def test_a_planted_inline_date_is_caught_on_each_side():
    clean = {"app/client/src/a.ts": "dayText(day)", "app/gotobeds_app/api/b.py": "day_text(facts)"}
    assert inline_dates(clean) == []
    planted = {**clean, "app/client/src/c.ts": "`${d.day_of_month} Mar`", "app/gotobeds_app/api/d.py": "MONTHS[m - 1]"}
    assert inline_dates(planted) == ["app/client/src/c.ts", "app/gotobeds_app/api/d.py"]
