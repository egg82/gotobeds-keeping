"""Map brushes and paper stains: a village and a tree from the cartography pack, and two stains shrunk and greyed to
a translucent wash."""
from PIL import Image

from ..model import Cut, whole
from ..sheets import STAINS, WIDMAN
from ..source import Source

WASH = (60, 66, 58)
WASH_ALPHA = 0.55


def stain(sprite_id: str, n: int, size: int) -> Cut:
    def make(src: Source) -> Image.Image:
        im = src.load(sprite_id, STAINS.format(n))
        im.thumbnail((size, size), Image.Resampling.LANCZOS)
        out = Image.new("RGBA", im.size, (*WASH, 0))
        alpha = bytes(int(v * WASH_ALPHA) for v in im.getchannel("A").tobytes())
        out.putalpha(Image.frombytes("L", im.size, alpha))
        return out

    return Cut(sprite_id, "paper", make, trim=False)


def cuts() -> list[Cut]:
    return [
        whole("village", "paper", WIDMAN + "Settlements/Villages/Village 003.png"),
        whole("tree", "paper", WIDMAN + "Trees/Individual Trees/Tree 004.png"),
        stain("stain_a", 1, 360),
        stain("stain_b", 10, 320),
    ]
