"""Runs every cut into the output directory: one PNG per sprite at `<kind>/<id>.png`, one MP3 per sound at
`<kind>/<id>.mp3`, then the manifest."""
import shutil
import tempfile
import time
from pathlib import Path

from PIL import Image

from . import audio, manifest
from .clip import Clip
from .model import Cut
from .source import Source
from .specs import all_clips, all_cuts


MIN_ICON_PIXELS = 36
"""The fewest opaque pixels a 16 px icon may have (the button, the smallest on purpose, has 36): a pick on an empty
or near-empty cell is refused rather than drawn as a dot."""


class NearlyEmpty(Exception):
    def __init__(self, sprite_id: str, opaque: int) -> None:
        super().__init__(f"icon {sprite_id!r} has {opaque} opaque pixels, under {MIN_ICON_PIXELS}")
        self.sprite_id = sprite_id
        self.opaque = opaque


def render(cut: Cut, src: Source) -> Image.Image:
    im = cut.make(src)
    if cut.kind == "icons":
        opaque = sum(1 for a in im.convert("RGBA").getchannel("A").get_flattened_data() if a)
        if opaque < MIN_ICON_PIXELS:
            raise NearlyEmpty(cut.id, opaque)
    box = im.getbbox()
    return im.crop(box) if cut.trim and box else im


def run(src_root: Path, out: Path, cuts: list[Cut] | None = None, clips: list[Clip] | None = None) -> dict[str, object]:
    """Cut everything, replacing the kind directories this tool owns (so a retired sprite leaves no stale file). Given
    `cuts` and no `clips`, only those sprites are cut.

    Every sprite and sound is rendered before anything is written: a missing source raises MissingSource and leaves
    the output untouched."""
    started = time.monotonic()
    chosen = all_cuts() if cuts is None else cuts
    sounds = (all_clips() if cuts is None else []) if clips is None else clips
    src = Source(src_root)
    images = [(c, render(c, src)) for c in chosen]
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".sound-") as tmp:
        rendered = audio.cut_all(sounds, src, Path(tmp))
        for kind in sorted({c.kind for c in chosen} | {c.kind for c in sounds}):
            shutil.rmtree(out / kind, ignore_errors=True)
        written: list[Path] = []
        extra: dict[Path, dict[str, object]] = {}
        for cut, im in images:
            path = out / cut.kind / f"{cut.id}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            im.save(path, optimize=True)
            written.append(path)
        for made in rendered:
            path = out / made.clip.kind / made.path.name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(made.path, path)
            written.append(path)
            loop = made.loop()
            entry: dict[str, object] = {**made.decoded()}
            if loop is not None:
                entry["loop"] = loop
            extra[path] = entry
            m = made.measured
            print(f"tool=assets event=sound id={made.clip.kind}/{made.clip.id} lufs_in={m.lufs} peak_in={m.peak} samples={m.samples} gain_db={made.gain_db}")
    result = manifest.write(out, written, src.digest(), extra)
    print(f"tool=assets event=cut files={len(written)} sources={len(src.used)} duration_s={time.monotonic() - started:.1f}")
    for kind, t in manifest.kinds_of(manifest.describe(out, written)).items():
        print(f"tool=assets event=kind kind={kind} files={t['files']} bytes={t['bytes']}")
    return result
