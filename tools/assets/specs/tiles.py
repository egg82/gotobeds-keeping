"""Wall, floor and hearth tiles (kept to their exact box where they tile)."""
from ..edits import teal_to_tan
from ..model import Cut, from_sheet
from ..sheets import HOMETOWN_INSIDE, TF_INSIDE
from ..source import crop


def cuts() -> list[Cut]:
    return [
        from_sheet("wall", "tiles", TF_INSIDE, (296, 226, 32, 16), trim=False),
        from_sheet("planks", "tiles", TF_INSIDE, (16, 144, 32, 16), trim=False),
        from_sheet("hearth", "tiles", TF_INSIDE, (336, 344, 48, 52)),
        Cut("counter_front", "tiles", lambda src: teal_to_tan(crop(src.load("counter_front", HOMETOWN_INSIDE), 64, 182, 64, 18)), trim=False),
    ]
