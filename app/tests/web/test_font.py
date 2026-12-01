"""The page's pixel face draws B as B: rendered from the label floor (11px) to speaker-name size (40px), "Bryony BG"
shows each B with two closed counters, which G never has, so "Bryony" cannot read "Gryony" (#220). The face is found
the way the page finds it: the first family of --pixel in style.css, and that family's @font-face file."""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CLIENT = Path(__file__).resolve().parents[2] / "client" / "src"
TEXT = "Bryony BG"
SIZES = range(11, 41)
Bitmap = list[list[bool]]


def bundled_face() -> Path:
    css = (CLIENT / "style.css").read_text()
    family = re.search(r'--pixel:\s*"([^"]+)"', css)
    assert family, "style.css sets no --pixel family"
    face = re.search(r'@font-face\s*{[^}]*font-family:\s*"' + re.escape(family[1]) + r'";[^}]*url\(([^)]+)\)', css)
    assert face, f"no @font-face for {family[1]}"
    return CLIENT / face[1]


def glyphs(face: Path, size: int) -> list[Bitmap]:
    """TEXT drawn on one line, cut at each advance, inked where coverage is at least half."""
    font = ImageFont.truetype(str(face), size, layout_engine=ImageFont.Layout.BASIC)
    ascent, descent = font.getmetrics()
    image = Image.new("L", (round(font.getlength(TEXT)) + 4, ascent + descent + 2), 0)
    ImageDraw.Draw(image).text((2, 1), TEXT, font=font, fill=255)
    cuts = [2 + round(font.getlength(TEXT[:i])) for i in range(len(TEXT) + 1)]
    cover, width = image.tobytes(), image.width
    return [[[cover[y * width + x] >= 128 for x in range(a, b)] for y in range(image.height)]
            for a, b in zip(cuts, cuts[1:])]


def counters(ink: Bitmap) -> int:
    """Regions of paper the ink encloses: 4-connected blank regions, less the one outside the glyph."""
    w = len(ink[0]) + 2
    blank = [[True] * w] + [[True] + [not px for px in row] + [True] for row in ink] + [[True] * w]
    h = len(blank)
    regions = 0
    for sy in range(h):
        for sx in range(w):
            if not blank[sy][sx]:
                continue
            regions += 1
            stack = [(sy, sx)]
            blank[sy][sx] = False
            while stack:
                y, x = stack.pop()
                for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= ny < h and 0 <= nx < w and blank[ny][nx]:
                        blank[ny][nx] = False
                        stack.append((ny, nx))
    return regions - 1


def test_counting_finds_two_counters_one_and_none() -> None:
    b = ["###.", "#..#", "###.", "#..#", "###."]
    o = ["###", "#.#", "###"]
    c = ["###", "#..", "###"]
    assert [counters([[ch == "#" for ch in row] for row in g]) for g in (b, o, c)] == [2, 1, 0]


def test_the_page_face_is_the_bundled_file() -> None:
    assert bundled_face().is_file(), bundled_face()


def test_every_b_has_two_counters_and_g_does_not_from_the_label_floor_up() -> None:
    face = bundled_face()
    for size in SIZES:
        drawn = glyphs(face, size)
        b, b2, g, o = drawn[0], drawn[7], drawn[8], drawn[3]
        assert sum(map(sum, b)) and sum(map(sum, g)), f"{size}px: nothing drawn"
        assert counters(b) == 2 and counters(b2) == 2, f"{size}px: B has {counters(b)} counters, so it reads as G"
        assert counters(g) < 2 and b != g, f"{size}px: G draws like B"
        if size in (11, 40):
            assert counters(o) == 1, f"{size}px: the o of Bryony shows no counter, so counting sees nothing"
