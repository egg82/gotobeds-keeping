"""Where a bundle's herbs sit on the hearth, and the geometry that checks the layout reads cleanly. A herb's `at` is
`(x, y)`: `x` a percentage of the bundle's width (so it holds as the page narrows), `y` in em from the bundle's top (so
it holds as the page scales). The page draws a herb's card centred on that point, and a thread from centre to centre.

The page's numbers, kept here so the case format and the layout check read one model: the bundle is `min(100%, 28em)`
wide, so a phone (390 wide: the layer's 356 px of content at a 13 px font) and a desktop (1440 wide) are the two widths
a card must clear; a card is a pixel frame, a label, what the fire does to it and its Light and Wet, never wider or
taller than `CARD_W` by `CARD_H` em at either (measured at both, with a `SHORT_MOST`-letter label, the widest case
the format allows)."""
from collections.abc import Sequence

Spot = tuple[float, float]
Box = tuple[float, float, float, float]

WIDTHS: dict[str, float] = {"phone": 356 / 13, "desktop": 28.0}
"""The bundle's width in em at each width the layout is checked at."""
CARD_W = 6.5
CARD_H = 8.0
SHORT_MOST = 9
"""The longest label a herb may carry, so its card stays within `CARD_W`."""
KNOT = 1.5
"""The side of the knot at a thread's middle, in em: the button that cuts it."""
CLEAR = 0.25
"""Room kept around a card, in em, beyond a thread's own width."""


def centre(at: Spot, width: float) -> Spot:
    """Where `at` is, in em from the bundle's top left, when the bundle is `width` em wide."""
    return at[0] / 100 * width, at[1]


def box(at: Spot, width: float, w: float = CARD_W, h: float = CARD_H) -> Box:
    x, y = centre(at, width)
    return x - w / 2, y - h / 2, x + w / 2, y + h / 2


def height(spots: Sequence[Spot]) -> float:
    """The bundle's height in em: down to the lowest card's bottom."""
    return max(y for _, y in spots) + CARD_H / 2


def inside(at: Spot) -> bool:
    """The card sits wholly inside the bundle at the narrowest width."""
    x0, y0, x1, _ = box(at, min(WIDTHS.values()))
    return x0 >= 0 and y0 >= 0 and x1 <= min(WIDTHS.values())


def overlap(a: Spot, b: Spot, width: float) -> bool:
    """Two cards at `a` and `b` share ground."""
    ax0, ay0, ax1, ay1 = box(a, width)
    bx0, by0, bx1, by1 = box(b, width)
    return ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1


def crosses(p: Spot, q: Spot, rect: Box) -> bool:
    """The segment p-q passes through `rect` (Liang-Barsky clipping)."""
    x0, y0, x1, y1 = rect
    lo, hi = 0.0, 1.0
    for d, near, far, start in ((q[0] - p[0], x0, x1, p[0]), (q[1] - p[1], y0, y1, p[1])):
        if d == 0:
            if not near < start < far:
                return False
            continue
        a, b = (near - start) / d, (far - start) / d
        lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
    return lo < hi


def grown(rect: Box, by: float) -> Box:
    return rect[0] - by, rect[1] - by, rect[2] + by, rect[3] + by


def blocked(spots: dict[str, Spot], ties: Sequence[tuple[str, str, str]], width: float) -> list[tuple[str, str]]:
    """Every (tie, herb) where the tie's thread runs through a herb's card that is not one of its two ends, or its knot
    lands on any card, when the bundle is `width` em wide. `ties` are (id, herb, herb)."""
    found: list[tuple[str, str]] = []
    for tie, a, b in ties:
        p, q = centre(spots[a], width), centre(spots[b], width)
        mid = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        knot = grown((mid[0], mid[1], mid[0], mid[1]), KNOT / 2 + CLEAR)
        for herb, at in spots.items():
            card = grown(box(at, width), CLEAR)
            if herb not in (a, b) and crosses(p, q, card):
                found.append((tie, herb))
            elif knot[0] < card[2] and card[0] < knot[2] and knot[1] < card[3] and card[1] < knot[3]:
                found.append((tie, herb))
    return found


def crossings(spots: dict[str, Spot], ties: Sequence[tuple[str, str, str]]) -> list[str]:
    """`blocked` at every width in `WIDTHS`, each finding as `<width name>:<tie id>:<herb id>`."""
    return [f"{name}:{tie}:{herb}" for name, width in WIDTHS.items() for tie, herb in blocked(spots, ties, width)]
