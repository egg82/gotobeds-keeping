"""16 px icons picked from the full-colour icon sheet by (column, row)."""
from ..model import Cut
from ..sheets import ICONS_16
from ..source import icon_cell

PICKS: dict[str, tuple[int, int]] = {
    "myrtle": (4, 18), "comfrey": (0, 18), "sage": (14, 18), "rosemary": (7, 18), "rue": (1, 18), "angelica": (6, 18), "valerian": (8, 18),
    "jar_grey": (13, 17), "jar_gold": (15, 17), "pot": (14, 17), "kettle": (11, 17), "mortar": (13, 53),
    "water": (8, 17), "locket": (4, 26), "mirror": (6, 26), "honey": (12, 17), "salt": (2, 16),
    "own_water": (0, 17), "linctus": (15, 20), "tooth": (10, 55), "bit": (6, 50), "ring_wat": (1, 50), "ring_gold": (3, 50), "ring_silver": (6, 50), "ribbon": (2, 51),
    "feather": (3, 51), "lead": (1, 53), "button": (0, 50), "nail": (6, 55), "stone": (9, 53), "grass": (14, 19),
    "note": (6, 24), "calendar": (1, 24), "book": (3, 23), "lantern": (11, 24), "fish": (4, 54),
    "reed_herb": (14, 19), "moss": (14, 18), "taper": (15, 26),
    "spirits": (6, 21), "sundew": (5, 18), "chestnut": (12, 21), "pins": (7, 25),
    "stocking": (0, 48), "red_wool": (2, 51), "touched_knot": (13, 24), "thorn": (5, 55), "eaves_earth": (4, 59),
    "thistledown": (0, 55), "dairy_cloth": (14, 52), "lead_shot": (14, 57),
    "key": (3, 22), "latch_string": (10, 32),
    "ginger": (0, 21), "mustard_seed": (10, 22), "camphor": (12, 22), "cloves": (4, 55), "pearl_barley": (14, 19), "goose_fat": (0, 17),
    "fog_syrup": (7, 17), "barley_water": (10, 16), "oil_of_cloves": (3, 17), "camphor_ointment": (15, 16), "warm_ginger": (10, 21),
    "goose_fat_rub": (1, 17), "angelica_draught": (6, 17), "mustard_plaster": (7, 59), "hot_salt_bag": (0, 16),
    "ditch": (14, 17), "mere": (13, 17), "fen": (7, 21), "braid": (10, 32), "shaving": (13, 59), "thread": (13, 24), "withy": (5, 30),
}  # fmt: skip


def cuts() -> list[Cut]:
    return [
        Cut(i, "icons", lambda src, i=i, c=c, r=r: icon_cell(src, i, ICONS_16, c, r), trim=False)
        for i, (c, r) in PICKS.items()
    ]
