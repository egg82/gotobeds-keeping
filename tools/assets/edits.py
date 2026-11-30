"""The pixel edits the mock-up applied to owned sprites: a recolour, a punched window, and two small additions to
existing icons (a knotted cord on a rope coil, pins in a bottle). Each starts from a cut sprite."""
import colorsys

from PIL import Image

from .source import crop

Rgba = tuple[int, int, int, int]


def teal_to_tan(im: Image.Image) -> Image.Image:
    """Hometown's teal-through-blue trim recoloured to the tan Time Fantasy wood."""
    data = bytearray(im.tobytes())
    for i in range(0, len(data), 4):
        r, g, b, a = data[i : i + 4]
        if not a:
            continue
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if 0.42 <= h <= 0.64 and s > 0.12:
            nr, ng, nb = colorsys.hsv_to_rgb(0.085, min(1, s * 0.9 + 0.12), v * 0.96)
            data[i : i + 3] = bytes((round(nr * 255), round(ng * 255), round(nb * 255)))
    return Image.frombytes("RGBA", im.size, bytes(data))


def punch_glass(tan: Image.Image, original: Image.Image) -> Image.Image:
    """The recoloured window with the original's blue glass made transparent, so a view shows through."""
    out = bytearray(tan.tobytes())
    raw = original.tobytes()
    for i in range(0, len(raw), 4):
        r, g, b, a = raw[i : i + 4]
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if a and 0.45 <= h <= 0.65 and s > 0.2 and v > 0.55:
            out[i : i + 4] = bytes(4)
    return Image.frombytes("RGBA", tan.size, bytes(out))


def put(im: Image.Image, points: list[tuple[int, int]], colour: Rgba) -> None:
    for xy in points:
        im.putpixel(xy, colour)


def rgb_at(im: Image.Image, x: int, y: int) -> tuple[int, ...]:
    px = im.getpixel((x, y))
    assert isinstance(px, tuple)
    return px[:3]


def knotted_cord(rope: Image.Image) -> Image.Image:
    """The rope coil with a tail that drops from its right side and carries three knots."""
    outline, dark, mid, light = (20, 21, 41, 255), (108, 60, 74, 255), (242, 139, 74, 255), (255, 255, 121, 255)
    cord = Image.new("RGBA", (16, 26))
    cord.alpha_composite(rope, (0, 0))
    tail = range(13, 26)
    put(cord, [(11, y) for y in tail] + [(13, y) for y in tail], outline)
    put(cord, [(12, y) for y in tail], mid)
    for ky in (16, 20, 24):
        put(cord, [(x, ky - 1) for x in range(10, 15)] + [(x, ky + 1) for x in range(10, 15)], outline)
        put(cord, [(10, ky), (14, ky)], outline)
        put(cord, [(11, ky)], dark)
        put(cord, [(12, ky)], light)
        put(cord, [(13, ky)], mid)
    return cord


def pinned_bottle(bottle: Image.Image) -> Image.Image:
    """The sealed bottle with its label cleared to dark glass and three pins inside."""
    glass, glass2, pin, head = (59, 64, 77, 255), (72, 69, 98, 255), (141, 168, 159, 255), (248, 198, 156, 255)
    label = ((179, 218, 219), (198, 136, 98), (116, 0, 17))
    out = bottle.copy()
    for y in range(9, 13):
        for x in range(4, 11):
            if rgb_at(out, x, y) in label:
                out.putpixel((x, y), glass)
    put(out, [(5, 12), (6, 11), (7, 10), (9, 12), (8, 11), (6, 10)], pin)
    put(out, [(8, 9), (5, 9)], head)
    put(out, [(9, 10)], glass2)
    return out


def window_cut(inside: Image.Image) -> Image.Image:
    box = crop(inside, 0, 117, 16, 18)
    return punch_glass(teal_to_tan(box), box)
