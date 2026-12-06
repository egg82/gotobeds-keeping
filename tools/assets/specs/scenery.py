"""Outdoor pieces for the window view and the fen: a causeway post, reeds, props placed once, the still figure, the villagers
at the church door, fog."""
from ..model import Cut, from_sheet, whole
from ..sheets import FIGURE, FOG, HOMETOWN_OUTSIDE, NPC_FRAME

FEN: dict[str, tuple[int, int, int, int]] = {
    "fen_tree": (241, 163, 14, 27),
    "fen_stump_a": (97, 241, 14, 14),
    "fen_stump_b": (112, 241, 16, 13),
    "fen_tuft_a": (132, 225, 9, 14),
    "fen_tuft_b": (144, 224, 16, 16),
    "fen_rock_a": (33, 147, 14, 9),
    "fen_rock_b": (53, 150, 9, 7),
}


CROWD = ("npc1_5", "npc2_2", "npc3_4", "npc2_6", "npc1_6")
"""The villagers of the Saturday crowd, one standing frame each from the kit's villager sheets (npc1 to npc4)."""


def cuts() -> list[Cut]:
    return [
        from_sheet("post", "scenery", HOMETOWN_OUTSIDE, (4, 32, 8, 16)),
        from_sheet("reeds", "scenery", HOMETOWN_OUTSIDE, (224, 33, 26, 32)),
        *(from_sheet(i, "scenery", HOMETOWN_OUTSIDE, box) for i, box in FEN.items()),
        whole("figure", "scenery", FIGURE),
        *(whole(f"crowd{n}_{face}", "scenery", NPC_FRAME.format(who, f"{face}_stand")) for n, who in enumerate(CROWD) for face in ("up", "left")),
        *(whole(f"fog{n}", "scenery", FOG.format(n)) for n in (1, 2)),
    ]
