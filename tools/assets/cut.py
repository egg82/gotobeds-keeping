"""Runs every cut into the output directory: one PNG per sprite at `<kind>/<id>.png`, then the manifest."""
import shutil
import time
from pathlib import Path

from PIL import Image

from . import manifest
from .model import Cut
from .source import Source
from .specs import all_cuts


def render(cut: Cut, src: Source) -> Image.Image:
    im = cut.make(src)
    box = im.getbbox()
    return im.crop(box) if cut.trim and box else im


def run(src_root: Path, out: Path, cuts: list[Cut] | None = None) -> dict[str, object]:
    """Cut everything, replacing the kind directories this tool owns (so a retired sprite leaves no stale file).

    Every sprite is rendered before anything is written: a missing sheet raises MissingSource and leaves the output
    untouched."""
    started = time.monotonic()
    chosen = all_cuts() if cuts is None else cuts
    src = Source(src_root)
    images = [(c, render(c, src)) for c in chosen]
    for kind in sorted({c.kind for c in chosen}):
        shutil.rmtree(out / kind, ignore_errors=True)
    written: list[Path] = []
    for cut, im in images:
        path = out / cut.kind / f"{cut.id}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path, optimize=True)
        written.append(path)
    result = manifest.write(out, written, src.digest())
    print(f"tool=assets event=cut files={len(written)} sheets={len(src.used)} duration_s={time.monotonic() - started:.1f}")
    for kind, t in manifest.kinds_of(manifest.describe(out, written)).items():
        print(f"tool=assets event=kind kind={kind} files={t['files']} bytes={t['bytes']}")
    return result
