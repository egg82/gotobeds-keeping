"""One sprite to cut: an id (unique, and the file's name), a kind (the output subdirectory) and how to make it."""
from collections.abc import Callable
from dataclasses import dataclass

from PIL import Image

from .source import Source, crop


@dataclass(frozen=True)
class Cut:
    id: str
    kind: str
    make: Callable[[Source], Image.Image]
    trim: bool = True  # crop to the opaque box; tiles keep their exact box


def from_sheet(sprite_id: str, kind: str, sheet: str, box: tuple[int, int, int, int], trim: bool = True) -> Cut:
    """A plain rectangle cut from a sheet."""
    return Cut(sprite_id, kind, lambda src: crop(src.load(sprite_id, sheet), *box), trim)


def whole(sprite_id: str, kind: str, sheet: str, trim: bool = True) -> Cut:
    """A whole file."""
    return Cut(sprite_id, kind, lambda src: src.load(sprite_id, sheet), trim)
