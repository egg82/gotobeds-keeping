"""One sound to cut: stems mixed at their gains, a window of the mix, and the loudness it is levelled to. Picks are data
in `specs/sound.py`; `audio.py` turns a clip into ffmpeg's arguments."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Stem:
    path: str
    """Relative to the packs root."""
    gain_db: float = 0.0


@dataclass(frozen=True)
class Window:
    """A stretch of the mix: from `start` for `dur` seconds (None keeps the rest), its end crossfaded into its start over
    `loop_xfade` seconds when set, so it loops without a seam (the source must hold that much past the end)."""
    start: float = 0.0
    dur: float | None = None
    loop_xfade: float = 0.0


@dataclass(frozen=True)
class Clip:
    id: str
    kind: str
    stems: tuple[Stem, ...]
    lufs: float
    """The integrated loudness the clip is levelled to with a plain gain, capped so its true peak stays under -1 dBTP."""
    start: float = 0.0
    dur: float | None = None
    """Seconds of the mix kept from `start`; None keeps the rest."""
    loop_xfade: float = 0.0
    """When set, the window's end is crossfaded into its start over this many seconds, so it loops without a seam. The
    source must hold that much past `start + dur`."""
    fade_in: float = 0.0
    fade_out: float = 0.0
    once: bool = False
    """Played once (the door's gust), not looped: no wrap-around padding and no loop points in the manifest."""
    level_as: str | None = None
    """Another clip's id, cut earlier: this one takes that clip's gain instead of its own `lufs`, so a thinned mix of a
    track stays as much quieter than the full mix as its stems make it."""
    channels: int = 2
    """1 or 2. A phone decodes every second of a buffer to 4 bytes a channel, so a bed with no stereo need is mono."""


def music(clip_id: str, folder: str, stems: dict[str, float], lufs: float, window: Window = Window(),
          level_as: str | None = None) -> Clip:
    """A loop mixed from stems that share a length (an adaptive track's layers), each at its gain in dB, cut to a window."""
    return Clip(clip_id, "music", tuple(Stem(f"{folder}/{name}", gain) for name, gain in stems.items()), lufs,
                start=window.start, dur=window.dur, loop_xfade=window.loop_xfade, level_as=level_as)
