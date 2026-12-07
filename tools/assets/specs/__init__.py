"""What gets cut: one module per kind of sprite, each exposing `cuts()`, and the sound's `clips()`."""
from ..clip import Clip
from ..model import Cut
from . import anim, dressing, exterior, faces, frames, icons, paper, props, rings, room, scenery, seasons, shelf, sound, tiles


def all_cuts() -> list[Cut]:
    found = [c for m in (tiles, props, anim, scenery, seasons, exterior, faces, icons, shelf, paper, frames, rings, room, dressing) for c in m.cuts()]
    ids = [(c.kind, c.id) for c in found]
    assert len(ids) == len(set(ids)), "two cuts share a kind and id"
    return found


def all_clips() -> list[Clip]:
    found = sound.clips()
    ids = [(c.kind, c.id) for c in found]
    assert len(ids) == len(set(ids)), "two clips share a kind and id"
    return found
