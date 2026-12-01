"""The page's 9-slice frames (kind `frames`) and the window's backdrops (kind `scenery`), drawn in code by `pixel.py`.
Each frame names its layers outside in. Amber in the inner line marks a live control; a dashed, dimmed line an idle one.
Most frames are shown with slice 2 (4 CSS px at 2x); the sheet frames have three layers, slice 3; the window's pane four."""
from collections.abc import Callable

from PIL import Image

from ..model import Cut
from ..pixel import AMB, AMB_D, AMB_L, CLEAR, G, OUTL, PAPER_HI, Layer, Rgba, alert_corners, alpha, backdrop, frame, hexa, pin_head

SOLID = False
DASHED = True

FRAMES: dict[str, tuple[list[Layer], Rgba]] = {
    "live": ([(OUTL, OUTL, SOLID), (AMB, AMB_D, SOLID)], alpha(G["g0"], 168)),
    "live_hi": ([(OUTL, OUTL, SOLID), (AMB_L, AMB, SOLID)], alpha(G["g2"], 210)),
    "alert": ([(OUTL, OUTL, SOLID), (AMB_L, AMB, SOLID)], alpha(G["g0"], 168)),
    "idle": ([(OUTL, OUTL, SOLID), (G["g5"], G["g5"], DASHED)], alpha(G["g0"], 128)),
    "dark": ([(OUTL, OUTL, SOLID), (G["g5"], G["g3"], SOLID)], alpha(G["g0"], 180)),
    "tray": ([(OUTL, OUTL, SOLID), (G["g4"], G["g2"], SOLID)], alpha(G["g0"], 115)),
    "paper": ([(OUTL, OUTL, SOLID), (PAPER_HI, G["g6"], SOLID)], G["g8"]),
    "paper_live": ([(OUTL, OUTL, SOLID), (AMB, AMB_D, SOLID)], G["g8"]),
    "pb": ([(OUTL, OUTL, SOLID), (PAPER_HI, G["g6"], SOLID)], hexa("#eef1ea")),
    "pb_idle": ([(G["g5"], G["g5"], DASHED), (PAPER_HI, PAPER_HI, SOLID)], CLEAR),
    "ink": ([(OUTL, OUTL, SOLID), (G["g4"], G["g0"], SOLID)], G["g1"]),
    "mark_set": ([(OUTL, OUTL, SOLID), (AMB, AMB_D, SOLID)], hexa("#f2f4ef")),
    "hearth": ([(OUTL, OUTL, SOLID), (G["g4"], hexa("#0d100f"), SOLID)], (0, 0, 0, 110)),
    "hearth_live": ([(OUTL, OUTL, SOLID), (AMB, AMB_D, SOLID)], (0, 0, 0, 110)),
    "herb": ([(OUTL, OUTL, SOLID), (hexa("#3a4540"), hexa("#26302c"), SOLID)], hexa("#1d2420")),
    "char": ([(OUTL, OUTL, SOLID), (AMB, AMB, DASHED)], hexa("#0d0f0e")),
    "wet": ([(OUTL, OUTL, SOLID), (G["g6"], G["g4"], SOLID)], hexa("#26302c")),
    "lit": ([(OUTL, OUTL, SOLID), (AMB_L, AMB, SOLID)], hexa("#1d2420")),
    "empty": ([(G["g6"], G["g6"], DASHED), (CLEAR, CLEAR, SOLID)], CLEAR),
    "day": ([(G["g4"], G["g4"], SOLID), (PAPER_HI, G["g7"], SOLID)], (255, 255, 255, 70)),
    "rumour": ([(G["g5"], G["g5"], DASHED), (CLEAR, CLEAR, SOLID)], CLEAR),
    "pin": ([(AMB_D, AMB_D, SOLID), (hexa("#fbe7c6"), AMB, SOLID)], hexa("#f3e2c4")),
    "sheet_paper": ([(OUTL, OUTL, SOLID), (G["g5"], G["g5"], SOLID), (PAPER_HI, G["g7"], SOLID)], G["g8"]),
    "sheet_wood": ([(OUTL, OUTL, SOLID), (hexa("#6b6453"), hexa("#3a342b"), SOLID), (G["g5"], G["g3"], SOLID)], CLEAR),
    "sheet_hearth": ([(OUTL, OUTL, SOLID), (hexa("#3a4540"), hexa("#0d100f"), SOLID), (hexa("#2d3632"), hexa("#0d100f"), SOLID)], CLEAR),
    # Dark, greyed wood: the room's grade applied by hand, since a filter on the pane would also grade the view inside.
    "wood": ([(OUTL, OUTL, SOLID), (hexa("#6b6453"), hexa("#4a4438"), SOLID), (hexa("#4a4438"), hexa("#3a342b"), SOLID),
              (hexa("#2a231b"), hexa("#2a231b"), SOLID)], CLEAR),
}

VIEWS = {"view_day": ("#9aa79f", "#c9d2ca"), "view_dusk": ("#5d6b63", "#8a988f")}


def drawn(sprite_id: str, kind: str, make: Callable[[], Image.Image]) -> Cut:
    """A sprite drawn in code: it reads no sheet, and keeps its exact box."""
    return Cut(sprite_id, kind, lambda _src: make(), trim=False)


def framed(name: str) -> Cut:
    layers, fill = FRAMES[name]
    im = (lambda: alert_corners(frame(layers, fill))) if name == "alert" else (lambda: frame(layers, fill))
    return drawn(name, "frames", im)


def cuts() -> list[Cut]:
    return [
        *(framed(name) for name in FRAMES),
        drawn("pin_head", "frames", pin_head),
        *(drawn(name, "scenery", lambda sky=sky: backdrop(*sky)) for name, sky in VIEWS.items()),
        drawn("view_dusk_edge", "scenery", lambda: backdrop(*VIEWS["view_dusk"]).crop((0, 0, 1, 128))),
    ]

