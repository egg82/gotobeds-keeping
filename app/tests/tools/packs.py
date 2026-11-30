"""Generated packs for the asset tools' tests: solid-colour sheets, never real art."""
from pathlib import Path

from PIL import Image

from assets.model import Cut
from assets.source import MissingSource, Source

SHEET = 1024


def paint(root: Path, sheet: str, colour: tuple[int, int, int, int], size: int = SHEET) -> Path:
    path = root / sheet
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (size, size), colour).save(path)
    return path


def fake_packs(root: Path, cuts: list[Cut]) -> int:
    """Create, as a solid sheet, every sheet the cuts ask for (found by running each cut until none is missing);
    returns how many were made."""
    src = Source(root)
    made = 0
    for c in cuts:
        while True:
            try:
                c.make(src)
                break
            except MissingSource as e:
                paint(root, e.sheet, (40 + made * 7 % 200, 90, 160, 255))
                made += 1
    return made
