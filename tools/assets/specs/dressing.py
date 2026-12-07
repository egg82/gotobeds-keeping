"""The room's dressing: the pieces the story sets in the room or takes out of it (content `room/dressing.json`), at the
room's one scale beside `room.py`'s furniture. Each is one whole object, cut plain, but for the bare plank (a wall
shelf's own board, under its jars). Lettice's two cups are the one mug, which the page sets down twice."""
from ..model import Cut, from_sheet
from ..sheets import CATACOMB_B, HOMETOWN_INSIDE, HOMETOWN_MASTER, HOMETOWN_OUTSIDE, ICONS_16, SHIP_B, TF_INSIDE, TF_OUTSIDE

Box = tuple[int, int, int, int]
PIECES: dict[str, tuple[str, Box]] = {
    "coat_ebba": (ICONS_16, (192, 688, 16, 16)),
    "coat_yours": (ICONS_16, (112, 672, 16, 16)),
    "calling_jug": (TF_OUTSIDE, (80, 50, 15, 13)),
    "chestnut_sack": (CATACOMB_B, (144, 229, 16, 24)),
    "pie_dish": (HOMETOWN_MASTER, (1695, 364, 18, 14)),
    "basket": (HOMETOWN_MASTER, (1409, 258, 14, 14)),
    "open_book": (HOMETOWN_MASTER, (1537, 338, 15, 8)),
    "report_paper": (HOMETOWN_INSIDE, (112, 0, 16, 10)),
    "notice_board": (HOMETOWN_INSIDE, (82, 0, 14, 10)),
    "shelf_plank": (HOMETOWN_INSIDE, (49, 108, 15, 4)),
    "linctus_jar": (TF_INSIDE, (626, 398, 14, 14)),
    "mug": (HOMETOWN_INSIDE, (208, 96, 16, 14)),
    "cord_coil": (SHIP_B, (32, 1, 17, 14)),
    "crates_pair": (HOMETOWN_INSIDE, (0, 18, 32, 28)),
    "crates_stack": (HOMETOWN_OUTSIDE, (80, 52, 33, 28)),
}
"""Whole objects: sheet and box in sheet pixels; the cut trims each to its opaque box."""



def cuts() -> list[Cut]:
    return [from_sheet(i, "room", sheet, box) for i, (sheet, box) in PIECES.items()]
