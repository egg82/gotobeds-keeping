"""UI sprites drawn in code, ported from the screen mock-up's `build_pixel.py`: 9-slice frames, the calendar's pin head
and the window's backdrop. Drawn at one art pixel per image pixel from the packs' palette (the outline of the icon
set, the scene's grey-greens and amber), so they need no source sheet."""
from PIL import Image

Rgba = tuple[int, int, int, int]
Layer = tuple[Rgba, Rgba, bool]  # top-left colour, bottom-right colour, dashed


def hexa(h: str, a: int = 255) -> Rgba:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def alpha(c: Rgba, a: int) -> Rgba:
    return (c[0], c[1], c[2], a)


OUTL = hexa("#141529")
G = {f"g{i}": hexa(v) for i, v in enumerate(
    ("#111715", "#1a221f", "#252f2b", "#33403a", "#4a5851", "#6b7a72", "#97a59c", "#c5cec6", "#e2e7df"))}
AMB, AMB_D, AMB_L = hexa("#e8a84e"), hexa("#9c6a2c"), hexa("#ffd08a")
PAPER_HI = hexa("#f8faf5")
CLEAR: Rgba = (0, 0, 0, 0)


def frame(layers: list[Layer], fill: Rgba, edge: int = 2) -> Image.Image:
    """A square-cornered 9-slice: `layers` outside in, each one pixel thick; the image is 2*len(layers)+edge across and
    the `edge` pixels between the corners tile. A dashed layer has period 2 along the edge, its corners always solid."""
    n = len(layers)
    size = 2 * n + edge
    im = Image.new("RGBA", (size, size), fill)
    p = im.load()
    assert p is not None
    for k, (tl, br, dashed) in enumerate(layers):
        lo, hi = k, size - 1 - k
        for i in range(lo, hi + 1):
            on = (not dashed) or ((i - n) % 2 == 0)
            corner = i < n or i > size - 1 - n
            c_tl = tl if (on or corner) else fill
            c_br = br if (on or corner) else fill
            p[i, lo] = c_tl
            p[lo, i] = c_tl
            p[i, hi] = c_br
            p[hi, i] = c_br
        p[hi, lo] = br
        p[lo, hi] = br
    return im


def alert_corners(im: Image.Image) -> Image.Image:
    """The live frame with solid amber corner blocks: something needs attention."""
    p = im.load()
    assert p is not None
    for cx, cy in ((0, 0), (4, 0), (0, 4), (4, 4)):
        for dx in (0, 1):
            for dy in (0, 1):
                p[cx + dx, cy + dy] = AMB_L if (dx, dy) != (1, 1) else AMB
    return im


def pin_head() -> Image.Image:
    """The calendar's 4 px pin head: amber, lit top-left, shaded bottom-right."""
    im = Image.new("RGBA", (4, 4), AMB)
    p = im.load()
    assert p is not None
    for i in range(4):
        p[i, 3] = p[3, i] = AMB_D
    p[0, 0] = AMB_L
    return im


LAND = [hexa(h) for h in ("#6f7f76", "#5a6a61", "#4b5952", "#3d4a43", "#2c3631")]
ROAD = [hexa(h) for h in ("#8d9b92", "#7e8c83", "#6e7c74", "#5d6b63")]
VIEW = 128


def _sky(s0: Rgba, s1: Rgba, x: int, y: int, horizon: int) -> Rgba:
    t = y / horizon
    band = min(4, int(t * 5))  # five flat bands, dithered at each step
    b = band + (1 if t * 5 - band > .75 and (x + y) % 2 == 0 else 0)
    tt = min(1, b / 4)
    return (round(s0[0] + (s1[0] - s0[0]) * tt), round(s0[1] + (s1[1] - s0[1]) * tt), round(s0[2] + (s1[2] - s0[2]) * tt), 255)


def _ground(x: int, y: int, horizon: int) -> Rgba:
    t = (y - horizon) / (VIEW - horizon)
    half = (1.5 + (33 - 1.5) * t) / 100 * VIEW  # the causeway, from a point on the horizon to most of the width
    off = abs(x + .5 - VIEW / 2)
    if off > half:
        return LAND[min(4, int(t * 5.5))]
    return ROAD[3] if abs(off - half) < 1 else ROAD[min(3, int(t * 4))]


def backdrop(sky0: str, sky1: str) -> Image.Image:
    """The window's view, 128 px square: sky in dithered bands down to the horizon at 48%, the fen below it, and the
    causeway running from the horizon's centre to the bottom edge."""
    im = Image.new("RGBA", (VIEW, VIEW))
    p = im.load()
    assert p is not None
    s0, s1 = hexa(sky0), hexa(sky1)
    horizon = round(VIEW * .48)
    for y in range(VIEW):
        for x in range(VIEW):
            p[x, y] = _sky(s0, s1, x, y, horizon) if y < horizon else _ground(x, y, horizon)
    return im
