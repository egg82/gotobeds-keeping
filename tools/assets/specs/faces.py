"""Portraits: 48 px cells in 4-wide sheets; `char` is the sheet and `index` the cell, read left to right, top down."""
from ..model import Cut, from_sheet
from ..sheets import FACES

FACE = 48
PORTRAITS: dict[str, tuple[str, int]] = {
    "bryony": ("char6", 1),
    "kit": ("char1", 7),
    "lettice": ("char3", 6),
    "coldhythe": ("char2", 3),
    "nan": ("char3", 1),  # the set's own older face, unedited: a hand-aged young face read as scarred
    "wilf": ("char2", 0),
    "josiah": ("char4", 0),
    "abner": ("char2", 6),
    "cobb": ("military2", 6),  # balding, spectacles, a white collar: the county's inspector of remedies
    "hob": ("char8", 6),  # bald, ginger moustache: the dairyman
    "ivy": ("char8", 4),  # a grey headcloth: the widow
    "amos": ("char8", 2),  # grey hair and beard under a hood: the old sexton
    "agnes": ("char8", 0),  # the roundest, youngest face in the set: Nan's daughter, nine for forty years
    "wat": ("military1", 0),  # grey at the temples, a heavy-browed, worn face: thirty-four looking fifty, the horse-dealer
    "tom": ("char1", 0),  # young, brown hair under a headband: Bryony's own age, working the reed beds
}


def cuts() -> list[Cut]:
    return [
        from_sheet(name, "faces", FACES.format(char), ((i % 4) * FACE, (i // 4) * FACE, FACE, FACE))
        for name, (char, i) in PORTRAITS.items()
    ]
