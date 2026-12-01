"""Cord drawn in code, ported from the screen mock-up's `build_pixel.py`: a twisted rope ellipse in the icon set's rope
colours, its knots and the wooden peg a ring hangs from. One art pixel per image pixel, like `pixel.py`."""
import math

from PIL import Image

from .pixel import OUTL, Rgba, hexa

# the icon set's rope coil
R_DARK, R_MID, R_HI = hexa("#6c3c4a"), hexa("#f28b4a"), hexa("#ffff79")
ROPE = (OUTL, R_MID, R_DARK, R_HI)
# the planks' wood
W_D, W_M, W_L = hexa("#7b463e"), hexa("#a6693e"), hexa("#c6995b")

Arc = tuple[float, float]


def _plot(im: Image.Image, x: int, y: int, c: Rgba) -> None:
    if 0 <= x < im.width and 0 <= y < im.height and c[3]:
        im.putpixel((x, y), c)


def _line(im: Image.Image, x0: float, y0: float, x1: float, y1: float, c: Rgba) -> None:
    """Bresenham, endpoints rounded."""
    ax, ay, bx, by = round(x0), round(y0), round(x1), round(y1)
    dx, dy = abs(bx - ax), -abs(by - ay)
    sx, sy = (1 if ax < bx else -1), (1 if ay < by else -1)
    err = dx + dy
    while True:
        _plot(im, ax, ay, c)
        if ax == bx and ay == by:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            ax += sx
        if e2 <= dx:
            err += dx
            ay += sy


def thick(im: Image.Image, x0: float, y0: float, x1: float, y1: float, core: Rgba) -> None:
    """A short cord: an outline one pixel wider each side, then a one-pixel core."""
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            _line(im, x0 + ox, y0 + oy, x1 + ox, y1 + oy, OUTL)
    _line(im, x0, y0, x1, y1, core)


def _in_arcs(a: float, arcs: list[Arc]) -> bool:
    return any((a0 <= a <= a1) if a0 <= a1 else (a >= a0 or a <= a1) for a0, a1 in arcs)


def ellipse_cord(im: Image.Image, cx: float, cy: float, rx: float, ry: float, arcs: list[Arc] | None = None,
                 colours: tuple[Rgba, Rgba, Rgba, Rgba] = ROPE) -> None:
    """A rope ellipse three pixels wide (outline, twisted core, outline). `arcs`: (a0, a1) degree ranges in screen
    angles (0 right, 90 down) to draw; None draws the whole ring."""
    o, mid, dark, hi = colours
    # d estimates distance to the curve and is at least t/2 at t pixels outside the bounding box, so nothing past a
    # 4-pixel margin can pass `d > 1.5`; scanning only the box is the same image, without visiting every pixel.
    x0, x1 = max(0, math.floor(cx - rx - 4)), min(im.width, math.ceil(cx + rx + 4))
    y0, y1 = max(0, math.floor(cy - ry - 4)), min(im.height, math.ceil(cy + ry + 4))
    # f*f against the squared gradient skips only pixels whose d is past 1.5 too (the 1.0001 covers rounding);
    # the rest get d exactly as before, so the image is the same and hypot runs on a fraction of the pixels.
    fx = {x: ((x + .5 - cx) / rx) ** 2 for x in range(x0, x1)}
    gx = {x: (2 * (x + .5 - cx) / rx ** 2) ** 2 for x in range(x0, x1)}
    for y in range(y0, y1):
        dy = y + .5 - cy
        fy, gy = (dy / ry) ** 2, (2 * dy / ry ** 2) ** 2
        for x in range(x0, x1):
            f = fx[x] + fy - 1
            if f * f > 2.2503 * max(gx[x] + gy, 1e-12):
                continue
            dx = x + .5 - cx
            d = abs(f) / max(1e-6, math.hypot(2 * dx / rx ** 2, 2 * dy / ry ** 2))
            if d > 1.5:
                continue
            if arcs is not None and not _in_arcs(math.degrees(math.atan2(dy * rx / ry, dx)) % 360, arcs):
                continue
            c = (hi if (x + y) % 4 == 0 else dark if (x + y) % 4 == 2 else mid) if d < .62 else o
            if _clear(im, x, y) or c is not o:
                im.putpixel((x, y), c)


def _clear(im: Image.Image, x: int, y: int) -> bool:
    px = im.getpixel((x, y))
    return not isinstance(px, tuple) or px[3] == 0


def peg(im: Image.Image) -> None:
    """The wooden peg at the top centre, six pixels square."""
    x0 = im.width // 2 - 3
    for y in range(6):
        for x in range(x0, x0 + 6):
            edge = y in (0, 5) or x in (x0, x0 + 5)
            im.putpixel((x, y), OUTL if edge else (W_L if y == 1 else W_M if y < 4 else W_D))


def tight_knot(im: Image.Image, x: int, y: int) -> None:
    """The closing knot pulled tight: a twisted block five pixels wide."""
    for yy in range(y - 2, y + 3):
        for xx in range(x - 3, x + 4):
            im.putpixel((xx, yy), OUTL)
    rows = ((R_HI, R_MID, R_MID, R_DARK, R_DARK), (R_MID, R_DARK, R_HI, R_MID, R_DARK), (R_DARK, R_MID, R_DARK, R_MID, R_DARK))
    for dy, row in zip((-1, 0, 1), rows):
        for dx, c in zip(range(-2, 3), row):
            im.putpixel((x + dx, y + dy), c)


def loose_knot(im: Image.Image, x: int, y: int) -> None:
    """The closing knot worked loose: an open loop with two frayed tails hanging free."""
    for sx in (-1, 1):
        thick(im, x + sx * 5, y - 1, x + sx * 10, y + 6, R_MID)
        im.putpixel((x + sx * 10, y + 7), R_HI)
    ellipse_cord(im, x + .5, y + .5, 5, 4)
