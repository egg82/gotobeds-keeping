"""What the gates scan: the tracked files (`git ls-files`), so build output and ignored files never count."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = {".py", ".ts", ".mjs"}


def tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [p.decode() for p in out.split(b"\0") if p and (ROOT / p.decode()).is_file()]


def source() -> list[str]:
    """Hand-written source: generated files live in their own `generated/` directories and are not counted."""
    return [p for p in tracked() if Path(p).suffix in SOURCE and "generated" not in Path(p).parts]
