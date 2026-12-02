"""The manifest written beside the cut set: every file's relative path, bytes and sha256 (and a sound's loop points,
which the page reads), per-kind totals, and one digest of the sources. The web server serves it from the volume at
/assets/manifest.json; this module only writes it."""
import hashlib
import json
from pathlib import Path

NAME = "manifest.json"
VERSION = 1


def describe(out: Path, written: list[Path], extra: dict[Path, dict[str, object]] | None = None) -> list[dict[str, object]]:
    files: list[dict[str, object]] = []
    for path in sorted(written):
        data = path.read_bytes()
        entry: dict[str, object] = {"path": path.relative_to(out).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        files.append(entry | (extra or {}).get(path, {}))
    return files


def kinds_of(files: list[dict[str, object]]) -> dict[str, dict[str, int]]:
    """Files and bytes per kind (the first path segment)."""
    totals: dict[str, dict[str, int]] = {}
    for f in files:
        kind = str(f["path"]).split("/", 1)[0]
        t = totals.setdefault(kind, {"files": 0, "bytes": 0})
        t["files"] += 1
        t["bytes"] += int(str(f["bytes"]))
    return dict(sorted(totals.items()))


def write(out: Path, written: list[Path], source_digest: str, extra: dict[Path, dict[str, object]] | None = None) -> dict[str, object]:
    files = describe(out, written, extra)
    manifest: dict[str, object] = {
        "version": VERSION,
        "source_digest": source_digest,
        "kinds": kinds_of(files),
        "files": files,
    }
    (out / NAME).write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return manifest
