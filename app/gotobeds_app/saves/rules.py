"""The rules a snapshot is made under: a digest of the app's own source and data, so a snapshot is read only by a build
whose replay would give the same state. Any change to the package, rules or not, starts every save's snapshot again,
which costs one whole-log replay per save and never a wrong state."""

from functools import cache
from hashlib import sha256
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
SKIPPED = {"build", "static", "__pycache__"}
"""The page bundle, the page shell and bytecode: nothing replay reads."""


def digest_of(root: Path) -> str:
    """Every `.py` and `.json` file under `root` outside SKIPPED, by path and content."""
    found = sha256()
    paths = sorted(p for p in root.rglob("*") if p.suffix in (".py", ".json") and not SKIPPED & set(p.relative_to(root).parts))
    for path in paths:
        found.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return found.hexdigest()[:32]


@cache
def rules_digest() -> str:
    return digest_of(PACKAGE)
