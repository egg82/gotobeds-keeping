"""Outdoor pieces for the window view and the fen: a causeway post, reeds, props placed once, the still figure, fog."""
from PIL import Image

from ..model import Cut, from_sheet, whole
from ..sheets import CHILDREN, FIGURE, FOG, HOMETOWN_OUTSIDE
from ..source import Source, crop

GROUND = 7
"""Rows below a figure's feet in the grown figure's file (her ground shadow): the view stands every figure by its bottom edge."""

FEN: dict[str, tuple[int, int, int, int]] = {
    "fen_tree": (241, 163, 14, 27),
    "fen_stump_a": (97, 241, 14, 14),
    "fen_stump_b": (112, 241, 16, 13),
    "fen_tuft_a": (132, 225, 9, 14),
    "fen_tuft_b": (144, 224, 16, 16),
    "fen_rock_a": (33, 147, 14, 9),
    "fen_rock_b": (53, 150, 9, 7),
}


def child(src: Source) -> Image.Image:
    """The pigtailed girl in blue from the children's sheet (standing, facing front), trimmed and set the grown figure's
    ground below her feet, so she stands on the same line as the figure beside her."""
    cell = crop(src.load("child", CHILDREN), 160, 128, 16, 32)
    box = cell.getbbox()
    assert box is not None
    body = cell.crop(box)
    out = Image.new("RGBA", (body.width, body.height + GROUND))
    out.alpha_composite(body, (0, 0))
    return out


def cuts() -> list[Cut]:
    return [
        from_sheet("post", "scenery", HOMETOWN_OUTSIDE, (4, 32, 8, 16)),
        from_sheet("reeds", "scenery", HOMETOWN_OUTSIDE, (224, 33, 26, 32)),
        *(from_sheet(i, "scenery", HOMETOWN_OUTSIDE, box) for i, box in FEN.items()),
        whole("figure", "scenery", FIGURE),
        Cut("child", "scenery", child, trim=False),
        *(whole(f"fog{n}", "scenery", FOG.format(n)) for n in (1, 2)),
    ]
