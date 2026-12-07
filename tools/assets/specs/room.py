"""The room's own art, drawn at one scale per view (the room mockups' crop table): the front room's timber wall, beam,
corner (door, stove's neighbours, chair, cabinet) and dressing (herb bunches, wall shelves, chest, pots, the counter's
books and bottles), and the back room's log wall, hearth, barrel, crates, drying rack, cauldron and work table pieces.
Each is one whole object, cut plain; the client grades it."""
from PIL import Image, ImageOps

from ..model import Cut, from_sheet
from ..sheets import FARM_FORT, FORT_A, HOMETOWN_INSIDE, HOMETOWN_MASTER, ICONS_16, TF_HOUSE, TF_INSIDE
from ..source import Source, crop

Box = tuple[int, int, int, int]
PIECES: dict[str, tuple[str, Box]] = {
    "door": (HOMETOWN_MASTER, (800, 112, 16, 31)),
    "lintel": (HOMETOWN_INSIDE, (64, 182, 18, 3)),
    "chair_side": (TF_INSIDE, (400, 456, 16, 24)),
    "chair_back": (TF_INSIDE, (416, 456, 16, 24)),
    "herb_cabinet": (HOMETOWN_INSIDE, (96, 143, 16, 33)),
    "apron_blue": (ICONS_16, (48, 656, 16, 16)),
    "apron_wet": (ICONS_16, (160, 656, 16, 16)),
    "herb_bunch_a": (HOMETOWN_INSIDE, (52, 80, 9, 14)),
    "herb_bunch_b": (HOMETOWN_INSIDE, (64, 80, 12, 14)),
    "wallshelf_a": (HOMETOWN_INSIDE, (49, 101, 15, 12)),
    "wallshelf_b": (HOMETOWN_INSIDE, (65, 101, 15, 12)),
    "wallshelf_c": (HOMETOWN_INSIDE, (81, 101, 15, 12)),
    "wallshelf_d": (HOMETOWN_INSIDE, (100, 101, 28, 12)),
    "chest": (HOMETOWN_INSIDE, (80, 48, 20, 17)),
    "herb_pot": (FARM_FORT, (578, 255, 12, 16)),
    "sack_pot": (HOMETOWN_INSIDE, (32, 33, 16, 29)),
    "open_pot": (HOMETOWN_INSIDE, (64, 48, 16, 15)),
    "book_stack": (HOMETOWN_INSIDE, (192, 96, 16, 14)),
    "bottles_brown": (HOMETOWN_INSIDE, (241, 96, 15, 14)),
    "barrel": (HOMETOWN_INSIDE, (48, 33, 16, 23)),
    "crates": (HOMETOWN_INSIDE, (0, 18, 16, 28)),
    "drying_rack": (FARM_FORT, (610, 148, 28, 22)),
    "hearth": (HOMETOWN_MASTER, (1488, 496, 17, 23)),
    "mortar": (ICONS_16, (240, 848, 16, 16)),
    "glow_jar": (HOMETOWN_MASTER, (1425, 449, 9, 12)),
    "books": (HOMETOWN_INSIDE, (176, 112, 12, 13)),
    "glass_bottles": (HOMETOWN_INSIDE, (178, 96, 14, 13)),
}
"""Whole objects: sheet and box in sheet pixels."""

TILES: dict[str, tuple[str, Box]] = {
    "beam": (HOMETOWN_INSIDE, (20, 1, 28, 8)),
    "counter_top": (HOMETOWN_INSIDE, (132, 10, 40, 40)),
    "log_wall": (TF_HOUSE, (112, 160, 48, 32)),
}
"""Pieces that tile, kept to their exact box."""

HALVED: dict[str, Box] = {"hook": (302, 270, 12, 14), "cauldron": (384, 0, 32, 32)}
"""The fort sheet is a 2x upscale of 16 px art: its boxes are in its own pixels, and every other pixel is kept."""


def halved(sprite_id: str, box: Box) -> Cut:
    def make(src: Source) -> Image.Image:
        im = crop(src.load(sprite_id, FORT_A), *box)
        return ImageOps.scale(im, 0.5, Image.Resampling.NEAREST)

    return Cut(sprite_id, "room", make)


def wall(src: Source) -> Image.Image:
    """The front room's tile: a panel of dark planks with its timber post over the panel's left edge, one per tile."""
    sheet = src.load("wall", HOMETOWN_MASTER)
    tile = crop(sheet, 403, 386, 42, 44)
    tile.paste(crop(sheet, 400, 386, 4, 44), (0, 0))
    return tile


def cuts() -> list[Cut]:
    return [
        Cut("wall", "room", wall, trim=False),
        *(from_sheet(i, "room", sheet, box) for i, (sheet, box) in PIECES.items()),
        *(from_sheet(i, "room", sheet, box, trim=False) for i, (sheet, box) in TILES.items()),
        *(halved(i, box) for i, box in HALVED.items()),
    ]
