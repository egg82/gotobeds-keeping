"""Animated strips: a candle (3 flicker frames at each of 4 heights as it burns down), fire, smoke, the shop door
swinging open and the iron stove's glowing coals (4 frames each)."""
from PIL import Image

from ..model import Cut
from ..sheets import HOMETOWN_DOORS, HOMETOWN_FIRES, HOMETOWN_OBJECTS, HOMETOWN_SMOKE
from ..source import Source, crop

FRAME = (16, 32)


def strip(src: Source, sprite_id: str, sheet: str, origins: list[tuple[int, int]]) -> Image.Image:
    """The frames cut at `origins` (16 x 32 each), laid left to right."""
    sheet_im = src.load(sprite_id, sheet)
    out = Image.new("RGBA", (FRAME[0] * len(origins), FRAME[1]))
    for f, (x, y) in enumerate(origins):
        out.alpha_composite(crop(sheet_im, x, y, *FRAME), (f * FRAME[0], 0))
    return out


def candle(k: int, y: int) -> Cut:
    sprite_id = f"candle_{k}"
    origins = [(f * 16, y) for f in range(3)]
    return Cut(sprite_id, "anim", lambda src: strip(src, sprite_id, HOMETOWN_OBJECTS, origins), trim=False)


def column(sprite_id: str, sheet: str, x: int = 16) -> Cut:
    """Four frames stacked down the sheet's column at `x` (the second by default)."""
    origins = [(x, f * 32) for f in range(4)]
    return Cut(sprite_id, "anim", lambda src: strip(src, sprite_id, sheet, origins), trim=False)


def cuts() -> list[Cut]:
    return [
        *(candle(k, y) for k, y in enumerate((128, 160, 192, 224))),
        column("fire", HOMETOWN_FIRES),
        column("stove", HOMETOWN_FIRES, 160),
        column("smoke", HOMETOWN_SMOKE),
        column("door_open", HOMETOWN_DOORS),
    ]
