"""A contact sheet of a cut set (each sprite enlarged on grey, labelled by kind and id) for a human to look at.
Never part of the set: write it outside the output directory."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

CELL = 160
COLS = 8


def sheet(out: Path) -> Image.Image:
    paths = sorted(p for p in out.rglob("*.png"))
    rows = max(1, (len(paths) + COLS - 1) // COLS)
    page = Image.new("RGBA", (COLS * CELL, rows * CELL), (90, 98, 94, 255))
    draw = ImageDraw.Draw(page)
    for k, path in enumerate(paths):
        with Image.open(path) as opened:
            im = opened.convert("RGBA")
        scale = max(1, min(3, (CELL - 20) // max(im.size)))
        big = ImageOps.scale(im, scale, Image.Resampling.NEAREST)
        x, y = (k % COLS) * CELL, (k // COLS) * CELL
        page.alpha_composite(big, (x + 4, y + 14))
        draw.text((x + 2, y + 1), f"{path.parent.name}/{path.stem}", fill=(255, 255, 0))
    return page
