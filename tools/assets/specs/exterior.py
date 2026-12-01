"""The shop seen from outside, for the front page: Time Fantasy's slate gable roof and half-timber wall, and Hometown's
pouch sign, lantern post and notice board. The wall is pieces of one plaster strip joined edge to edge, lit or shuttered;
the lit window's panes are cut alone, so the page can leave them out of the grade and the candlelight stays warm."""
from PIL import Image

from ..model import Cut, from_sheet
from ..sheets import HOMETOWN_TOWN, TF_HOUSE
from ..source import Source, crop

STRIP_Y, STRIP_H = 64, 32
# Pieces of the plaster strip by x span, in the order they stand: corner post, window, door gap, panel, end post. The
# shuttered window is the shutters (193-226) closed off by the lit window's last three columns, so it stands exactly
# where the lit one does and nothing moves when the shop lights up; 226-229 would take a sliver of the next post.
CORNER, LIT, DOOR_GAP, PANEL, END = (64, 68), (160, 196), (68, 100), (100, 120), (48, 62)
SHUT: list[tuple[int, int]] = [(193, 226), (193, 196)]

TOWN: dict[str, tuple[int, int, int, int]] = {
    "sign_pouch": (80, 0, 16, 16),
    "lantern_post": (48, 16, 16, 32),
    "notice": (96, 16, 32, 32),
}


def hstack(parts: list[Image.Image]) -> Image.Image:
    out = Image.new("RGBA", (sum(p.width for p in parts), max(p.height for p in parts)))
    x = 0
    for p in parts:
        out.alpha_composite(p, (x, out.height - p.height))
        x += p.width
    return out


def wall(src: Source, sprite_id: str, window: list[tuple[int, int]]) -> Image.Image:
    house = src.load(sprite_id, TF_HOUSE)
    spans = [CORNER, *window, DOOR_GAP, PANEL, END]
    return hstack([crop(house, a, STRIP_Y, b - a, STRIP_H) for a, b in spans])


def warm_panes(src: Source) -> Image.Image:
    """Only the lit window's yellow pane pixels, in place over its 32 px square; the rest transparent."""
    panes = crop(src.load("window_panes", TF_HOUSE), LIT[0], STRIP_Y, 32, STRIP_H)
    data = bytearray(panes.tobytes())
    for i in range(0, len(data), 4):
        r, g, b = data[i : i + 3]
        if not (r > 190 and g > 150 and b < 140):
            data[i : i + 4] = bytes(4)
    return Image.frombytes("RGBA", panes.size, bytes(data))


def cuts() -> list[Cut]:
    return [
        from_sheet("roof", "scenery", TF_HOUSE, (642, 140, 112, 85)),
        Cut("wall_lit", "scenery", lambda src: wall(src, "wall_lit", [LIT]), trim=False),
        Cut("wall_shut", "scenery", lambda src: wall(src, "wall_shut", SHUT), trim=False),
        Cut("window_panes", "scenery", warm_panes, trim=False),
        from_sheet("chimney", "scenery", TF_HOUSE, (16, 354, 16, 18)),
        *(from_sheet(i, "scenery", HOMETOWN_TOWN, box) for i, box in TOWN.items()),
    ]
