"""The window's fen props in the seasons' own colours (cut from the Four Seasons terrain pack, which lays its outdoor
sheet out as Hometown does, so the boxes are `scenery.FEN`'s), the winter conifer that stands for the tree, and the
sill pieces a season sets on the window's ledge. The thaw has no sheet of its own and uses the plain props."""
from ..model import Cut, from_sheet
from ..sheets import FOUR_SEASONS_OUTSIDE, TF_WINTER_TILES
from .scenery import FEN

SHEETS = {"winter": FOUR_SEASONS_OUTSIDE.format("winter"), "green": FOUR_SEASONS_OUTSIDE.format("spring"),
          "harvest": FOUR_SEASONS_OUTSIDE.format("fall")}

# Sill pieces: (season, id, sheet, box). Boxes are generous; the cut trims to the opaque pixels.
SILL: list[tuple[str, str, str, tuple[int, int, int, int]]] = [
    ("winter", "sill_winter", SHEETS["winter"], (193, 195, 13, 13)),
    ("thaw", "sill_thaw", SHEETS["green"], (68, 102, 10, 8)),
    ("green", "sill_green", SHEETS["green"], (97, 96, 12, 14)),
    ("harvest", "sill_harvest", SHEETS["harvest"], (66, 224, 13, 14)),
]


def cuts() -> list[Cut]:
    props = [from_sheet(f"{i}_{season}", "scenery", sheet, box)
             for season, sheet in SHEETS.items() for i, box in FEN.items() if not (season == "winter" and i == "fen_tree")]
    return [
        *props,
        from_sheet("fen_tree_winter", "scenery", TF_WINTER_TILES, (99, 130, 26, 29)),
        *(from_sheet(i, "scenery", sheet, box) for _, i, sheet, box in SILL),
    ]
