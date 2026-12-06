"""Furniture and small props for the shop interior: Hometown's interior sheet recoloured to the tan wood, a door, a
window with its glass punched out, the two edited icons (the knotted cord, the pinned bottle), and the tall brown crock
from the town sheet, the everyday bottle's vessel, recoloured like the rest (only its dark mouth changes)."""
from ..edits import knotted_cord, pinned_bottle, teal_to_tan, window_cut
from ..model import Cut
from ..sheets import HOMETOWN_DOORS, HOMETOWN_INSIDE, HOMETOWN_TOWN, ICONS_16
from ..source import Source, crop, icon_cell

Box = tuple[int, int, int, int]
INTERIOR: dict[str, Box] = {
    "bookcase": (0, 144, 64, 52),
    "herb_cabinet": (96, 144, 16, 32),
    "wallshelf_a": (48, 101, 16, 11),
    "wallshelf_b": (64, 101, 16, 11),
    "book_closed": (176, 112, 16, 16),
    "bottles_brown": (240, 96, 16, 24),
    "mug": (208, 96, 16, 16),
}


def interior(sprite_id: str, box: Box) -> Cut:
    return Cut(sprite_id, "props", lambda src: teal_to_tan(crop(src.load(sprite_id, HOMETOWN_INSIDE), *box)))


def cuts() -> list[Cut]:
    def rope(src: Source, sprite_id: str):
        return knotted_cord(icon_cell(src, sprite_id, ICONS_16, 13, 24))

    return [
        *(interior(i, b) for i, b in INTERIOR.items()),
        Cut("window_frame", "props", lambda src: window_cut(src.load("window_frame", HOMETOWN_INSIDE))),
        Cut("door", "props", lambda src: teal_to_tan(crop(src.load("door", HOMETOWN_DOORS), 16, 0, 16, 32))),
        Cut("cord_knots", "props", lambda src: rope(src, "cord_knots")),
        Cut("cord_icon", "props", lambda src: rope(src, "cord_icon").crop((0, 0, 16, 18))),
        Cut("crock", "props", lambda src: teal_to_tan(crop(src.load("crock", HOMETOWN_TOWN), 49, 114, 14, 21))),
        Cut("bottle_pins", "props", lambda src: pinned_bottle(icon_cell(src, "bottle_pins", ICONS_16, 4, 17))),
    ]
