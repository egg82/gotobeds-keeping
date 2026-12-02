"""Keepings as charm rings (kind `rings`), drawn in code from the mock-up's `build_pixel.py` by `rope.py`.

On the back-room wall a keeping hangs from its peg: `tight`, a taut circle with its knot pulled close, or `slack`, an
oval sagging from a knot worked loose. The disc is what a face sits on inside the ring. No charms are baked in: which
charms a ring holds is the player's answer, and art at a public URL must never carry one.

On the brewing table a threading is played on `cord`, a closed grey cord of CORD pixels with places round it at the
radius RADIUS, the first at the top and the rest clockwise. `arc<n>_<i>` is the thick amber stretch drawn over the cord
from place i to place i+1 of n, the mark of two neighbours acting on each other; every n a case may have is cut. Places
are `socket` (a charm in it), `socket_empty` and `socket_live` (the empty place the guide is pointing at), 22 px."""
import math

from PIL import Image

from ..model import Cut
from ..pixel import AMB, AMB_D, AMB_L, CLEAR, G, OUTL, Rgba
from ..rope import ellipse_cord, loose_knot, peg, tight_knot
from .frames import drawn

WALL_W, WALL_H = 56, 72
CORD = 150
RADIUS = 54  # 36% of CORD, the mock-up's proportion; the page places sockets on the same circle
PLACES = range(2, 11)  # up to the releasing's MAX_PLACES, 10; the threading's is 7
GREY_CORD = (OUTL, G["g7"], G["g6"], G["g8"])
AMBER_CORD = (OUTL, AMB, AMB_D, AMB_L)


def tight() -> Image.Image:
    im = Image.new("RGBA", (WALL_W, WALL_H), CLEAR)
    peg(im)
    ellipse_cord(im, WALL_W / 2, 27, 20, 20)
    tight_knot(im, WALL_W // 2, 7)
    return im


def slack() -> Image.Image:
    im = Image.new("RGBA", (WALL_W, WALL_H), CLEAR)
    peg(im)
    ellipse_cord(im, WALL_W / 2, 36, 15, 27)
    loose_knot(im, WALL_W // 2, 9)
    return im


def disc() -> Image.Image:
    im = Image.new("RGBA", (24, 24), CLEAR)
    for y in range(24):
        for x in range(24):
            d = math.hypot(x + .5 - 12, y + .5 - 12)
            if d <= 12:
                im.putpixel((x, y), OUTL if d > 11 else G["g7"])
    return im


def socket(ring: Rgba | None, fill: Rgba, dashed: bool = False) -> Image.Image:
    """A 22 px place: an outlined ring line round a filled middle; with no `ring`, a dashed grey outline only."""
    size = 22
    im = Image.new("RGBA", (size, size), CLEAR)
    for y in range(size):
        for x in range(size):
            d = math.hypot(x + .5 - size / 2, y + .5 - size / 2)
            a = math.atan2(y + .5 - size / 2, x + .5 - size / 2)
            on = not dashed or int((a + math.pi) / (2 * math.pi) * 16) % 2 == 0
            if 9 < d <= 11 and on and ring is None:
                im.putpixel((x, y), G["g6"])
            elif 10 < d <= 11 and on:
                im.putpixel((x, y), OUTL)
            elif 9 < d <= 10 and on and ring is not None:
                im.putpixel((x, y), ring)
            elif d <= 9 and fill[3]:
                im.putpixel((x, y), fill)
    return im


def cord() -> Image.Image:
    im = Image.new("RGBA", (CORD, CORD), CLEAR)
    ellipse_cord(im, CORD / 2, CORD / 2, RADIUS, RADIUS, colours=GREY_CORD)
    return im


def arc(n: int, i: int) -> Image.Image:
    """Place i to place i + 1 of n, as the cord drawn again in amber two pixels fatter."""
    a0 = (-90 + i * 360 / n) % 360
    a1 = (-90 + (i + 1) * 360 / n) % 360
    im = Image.new("RGBA", (CORD, CORD), CLEAR)
    for dr in (-1, 0, 1):
        ellipse_cord(im, CORD / 2, CORD / 2, RADIUS + dr, RADIUS + dr, arcs=[(a0, a1)], colours=AMBER_CORD)
    return im


def cuts() -> list[Cut]:
    return [
        drawn("tight", "rings", tight),
        drawn("slack", "rings", slack),
        drawn("disc", "rings", disc),
        drawn("socket", "rings", lambda: socket(G["g6"], G["g1"])),
        drawn("socket_empty", "rings", lambda: socket(None, CLEAR, dashed=True)),
        drawn("socket_live", "rings", lambda: socket(AMB, G["g1"])),
        drawn("cord", "rings", cord),
        *(drawn(f"arc{n}_{i}", "rings", lambda n=n, i=i: arc(n, i)) for n in PLACES for i in range(n)),
    ]
