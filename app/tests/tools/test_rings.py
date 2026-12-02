"""The keepings' rings drawn in code: the wall's two cords, and the threading cord with a stretch for every pair of
neighbouring places a case can have (the releasing's most, which is more than the threading's), each lying on the circle the page places sockets on."""
import math

from PIL import Image

from assets.specs import rings
from gotobeds_app.minigames.ring.unthread.parse import MAX_PLACES


def opaque(im: Image.Image) -> list[tuple[int, int]]:
    alpha = im.getchannel("A")
    return [(x, y) for y in range(im.height) for x in range(im.width) if alpha.getpixel((x, y))]


def test_every_place_count_has_one_stretch_per_neighbouring_pair() -> None:
    ids = {c.id for c in rings.cuts() if c.kind == "rings"}
    for n in rings.PLACES:
        assert {f"arc{n}_{i}" for i in range(n)} <= ids, n
    assert max(rings.PLACES) == MAX_PLACES and f"arc{max(rings.PLACES)}_{max(rings.PLACES)}" not in ids


def test_a_stretch_lies_on_the_cord_and_the_stretches_of_a_ring_go_all_the_way_round() -> None:
    centre = rings.CORD / 2
    for n in (3, 7, 10):
        angles: set[int] = set()
        for i in range(n):
            px = opaque(rings.arc(n, i))
            assert px, (n, i)
            assert all(abs(math.hypot(x + .5 - centre, y + .5 - centre) - rings.RADIUS) < 4 for x, y in px), (n, i)
            angles |= {round(math.degrees(math.atan2(y + .5 - centre, x + .5 - centre))) % 360 for x, y in px}
        assert len(angles) > 350, n


def test_the_wall_rings_hang_from_a_peg_and_the_slack_one_sags_lower() -> None:
    tight, slack = rings.tight(), rings.slack()
    assert tight.size == slack.size == (rings.WALL_W, rings.WALL_H)
    assert tight.getpixel((rings.WALL_W // 2, 2)) == slack.getpixel((rings.WALL_W // 2, 2)), "the same peg"
    assert lowest(slack) > lowest(tight) + 10


def lowest(im: Image.Image) -> int:
    return max(y for _x, y in opaque(im))
