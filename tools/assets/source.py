"""The packs root: loads sheets from it and records which ones a run read, so the manifest can digest the sources."""
import hashlib
from pathlib import Path

from PIL import Image


class MissingSource(Exception):
    """A sprite's source sheet is not under the packs root; names the sprite's id and the sheet's relative path."""

    def __init__(self, sprite_id: str, sheet: str) -> None:
        super().__init__(f"sprite {sprite_id!r}: source sheet {sheet!r} not found under the packs root")
        self.sprite_id = sprite_id
        self.sheet = sheet


class Source:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.used: dict[str, str] = {}  # relative sheet path -> sha256 of its bytes
        self._cache: dict[str, Image.Image] = {}

    def load(self, sprite_id: str, sheet: str) -> Image.Image:
        """The sheet as RGBA. Every call returns a copy, so an edit never leaks into the next cut from the sheet."""
        if sheet not in self._cache:
            path = self.root / sheet
            if not path.is_file():
                raise MissingSource(sprite_id, sheet)
            self.used[sheet] = hashlib.sha256(path.read_bytes()).hexdigest()
            with Image.open(path) as im:
                self._cache[sheet] = im.convert("RGBA")
        return self._cache[sheet].copy()

    def file(self, item_id: str, rel: str) -> Path:
        """A source file's path (a sound's stem), recorded for the digest like a sheet."""
        path = self.root / rel
        if not path.is_file():
            raise MissingSource(item_id, rel)
        if rel not in self.used:
            h = hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda: f.read(1 << 20), b""):
                    h.update(block)
            self.used[rel] = h.hexdigest()
        return path

    def digest(self) -> str:
        """One hash over the sheets read (path and content hash, sorted): changes when any source sheet does."""
        h = hashlib.sha256()
        for sheet in sorted(self.used):
            h.update(f"{sheet}\0{self.used[sheet]}\n".encode())
        return h.hexdigest()


def crop(im: Image.Image, x: int, y: int, w: int, h: int) -> Image.Image:
    return im.crop((x, y, x + w, y + h))


def icon_cell(src: Source, sprite_id: str, sheet: str, col: int, row: int, size: int = 16) -> Image.Image:
    """One cell of an icon sheet laid out as a grid of `size` pixel squares."""
    return crop(src.load(sprite_id, sheet), col * size, row * size, size, size)
