"""The jars on the front room's arranging shelves (content/data/front/shelves.json names each by id): bottles, flasks
and jars from the full-colour icon sheet's potion rows, by (column, row). Each cell is used by no other icon, so a jar
on a shelf never looks like something the shop holds."""
from ..model import Cut
from ..sheets import ICONS_16
from ..source import icon_cell

PICKS: dict[str, tuple[int, int]] = {
    "jar_flask_grey": (0, 17), "jar_flask_red": (1, 17), "jar_flask_blue": (2, 17), "jar_flask_gold": (3, 17),
    "jar_vial": (10, 16), "jar_tall_red": (5, 17), "jar_tall_green": (6, 17), "jar_capped": (7, 17),
    "jar_wide_blue": (9, 17), "jar_pink": (10, 17), "jar_squat": (9, 16),
}  # fmt: skip


def cuts() -> list[Cut]:
    return [
        Cut(i, "icons", lambda src, i=i, c=c, r=r: icon_cell(src, i, ICONS_16, c, r), trim=False)
        for i, (c, r) in PICKS.items()
    ]
