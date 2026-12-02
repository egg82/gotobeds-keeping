"""Cuts a clip with ffmpeg in two passes: the mixed window is measured (sample count, and loudnorm's integrated
loudness and true peak, refused outside -70..0 LUFS, since a failed measurement once read as 0.0 on every file), then
encoded with one plain gain, never compression, so a loop's seam survives. ffmpeg is `FFMPEG` or the one on PATH.

A loop is written with PAD_S of its own end before it and of its own start after it. Browsers disagree on how much
MP3 encoder padding they strip (measured: Chromium all of it, Firefox and WebKit leave 30-45 ms), so the page loops
the region the manifest names (`loop`: start and length); any region of the loop's length inside the padded file is a
rotation of the loop, so a decoder's few extra milliseconds shift the phase and never open a gap."""
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .clip import Clip
from .source import Source

QUALITY = {"music": 5, "ambience": 6}
"""LAME VBR quality per kind (lower is better and larger); a kind not listed gets 5."""
PEAK_CEILING = -1.0
RATE = 44100
PAD_S = 0.25
LAYOUT = {1: "mono", 2: "stereo"}


class MeasureFailed(Exception):
    pass


@dataclass(frozen=True)
class Measured:
    lufs: float
    peak: float
    samples: int


def _n(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".")


def _window(clip: Clip) -> list[str]:
    a = clip.start
    if clip.loop_xfade > 0:
        if clip.dur is None:
            raise ValueError(f"clip {clip.id!r}: a loop crossfade needs a duration")
        b, x = a + clip.dur, clip.loop_xfade
        return [
            "[m]asplit=3[p][q][r]",
            f"[p]atrim=start={_n(a + x)}:end={_n(b)},asetpts=PTS-STARTPTS[body]",
            f"[q]atrim=start={_n(b)}:end={_n(b + x)},asetpts=PTS-STARTPTS,afade=t=out:st=0:d={_n(x)}:curve=qsin[tail]",
            f"[r]atrim=start={_n(a)}:end={_n(a + x)},asetpts=PTS-STARTPTS,afade=t=in:st=0:d={_n(x)}:curve=qsin[head]",
            "[tail][head]amix=inputs=2:normalize=0[seam]",
            "[body][seam]concat=n=2:v=0:a=1[w]",
        ]
    if clip.dur is not None:
        return [f"[m]atrim=start={_n(a)}:end={_n(a + clip.dur)},asetpts=PTS-STARTPTS[w]"]
    if a > 0:
        return [f"[m]atrim=start={_n(a)},asetpts=PTS-STARTPTS[w]"]
    return ["[m]anull[w]"]


def _wrap(samples: int) -> list[str]:
    """The loop of `samples` at [f] with PAD_S of its end before it and of its start after it, at [pd]."""
    pad = round(PAD_S * RATE)
    if samples <= pad:
        raise ValueError(f"a loop of {samples} samples is shorter than its padding")
    return [
        "[f]asplit=3[f1][f2][f3]",
        f"[f1]atrim=start_sample={samples - pad},asetpts=PTS-STARTPTS[pre]",
        f"[f3]atrim=end_sample={pad},asetpts=PTS-STARTPTS[post]",
        "[pre][f2][post]concat=n=3:v=0:a=1[pd]",
    ]


def graph(clip: Clip, tail: str, wrap: int | None = None) -> str:
    """The filter graph: each stem at its gain, summed, windowed, faded, wrapped when `wrap` gives the loop's sample
    count, then `tail` (a measurement or the gain)."""
    if clip.fade_out > 0 and clip.dur is None:
        raise ValueError(f"clip {clip.id!r}: a fade out needs a duration")
    chains = [
        f"[{k}:a]aformat=sample_rates={RATE}:channel_layouts={LAYOUT[clip.channels]},volume={_n(s.gain_db)}dB[s{k}]"
        for k, s in enumerate(clip.stems)
    ]
    n = len(clip.stems)
    chains.append("".join(f"[s{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0:duration=longest[m]" if n > 1 else "[s0]anull[m]")
    chains += _window(clip)
    fades: list[str] = []
    if clip.fade_in > 0:
        fades.append(f"afade=t=in:st=0:d={_n(clip.fade_in)}")
    if clip.fade_out > 0 and clip.dur is not None:
        fades.append(f"afade=t=out:st={_n(clip.dur - clip.fade_out)}:d={_n(clip.fade_out)}")
    if wrap is None:
        chains.append("[w]" + ",".join([*fades, tail]) + "[out]")
    else:
        chains.append("[w]" + ",".join(fades or ["anull"]) + "[f]")
        chains += _wrap(wrap)
        chains.append(f"[pd]{tail}[out]")
    return ";".join(chains)


def gain_for(lufs: float, true_peak: float, target: float) -> float:
    """The plain gain that brings `lufs` to `target`, lowered so the true peak stays at or under the ceiling."""
    return round(min(target - lufs, PEAK_CEILING - true_peak), 2)


def _ffmpeg() -> str:
    return os.environ.get("FFMPEG", "ffmpeg")


def _inputs(clip: Clip, src: Source) -> list[str]:
    args: list[str] = []
    for stem in clip.stems:
        args += ["-i", str(src.file(clip.id, stem.path))]
    return args


def measure(clip: Clip, src: Source) -> Measured:
    """The mixed window's sample count, integrated loudness and true peak, before any gain."""
    cmd = [_ffmpeg(), "-hide_banner", "-nostats", *_inputs(clip, src), "-filter_complex",
           graph(clip, "astats=measure_perchannel=none,loudnorm=print_format=json"), "-map", "[out]", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True).stderr
    counted = re.findall(r"Number of samples: (\d+)", err)
    try:
        found = json.loads(err[err.rindex("{"): err.rindex("}") + 1])
        lufs, peak = float(found["input_i"]), float(found["input_tp"])
    except (ValueError, KeyError) as e:
        raise MeasureFailed(f"clip {clip.id!r}: no loudness in ffmpeg's output") from e
    if not counted or int(counted[-1]) == 0:
        raise MeasureFailed(f"clip {clip.id!r}: no sample count in ffmpeg's output")
    if not -70 < lufs < 0:
        raise MeasureFailed(f"clip {clip.id!r}: loudness {lufs} is outside -70..0, so the measurement failed")
    return Measured(lufs, peak, int(counted[-1]))


def encode(clip: Clip, src: Source, gain_db: float, samples: int, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [_ffmpeg(), "-hide_banner", "-nostats", "-loglevel", "error", "-y", *_inputs(clip, src), "-filter_complex",
           graph(clip, f"volume={_n(gain_db)}dB", None if clip.once else samples), "-map", "[out]", "-c:a", "libmp3lame",
           "-q:a", str(QUALITY.get(clip.kind, 5)), "-ar", str(RATE), "-ac", str(clip.channels), "-map_metadata", "-1", "-fflags",
           "+bitexact", "-flags:a", "+bitexact", str(path)]
    subprocess.run(cmd, check=True)


@dataclass(frozen=True)
class Cut:
    clip: Clip
    path: Path
    measured: Measured
    gain_db: float

    def loop(self) -> dict[str, float] | None:
        """Where the page loops this file, in seconds: past the padding, for the loop's exact length."""
        return None if self.clip.once else {"start_s": PAD_S, "length_s": self.measured.samples / RATE}

    def decoded(self) -> dict[str, float | int]:
        """What a page decodes: the file's length with its padding, and its channels (its memory is their product)."""
        return {"seconds": round(self.measured.samples / RATE + (0 if self.clip.once else 2 * PAD_S), 4), "channels": self.clip.channels}


def cut_all(clips: list[Clip], src: Source, render_dir: Path) -> list[Cut]:
    """Every clip measured and encoded under `render_dir`, in order (a `level_as` names a clip before it)."""
    gains: dict[str, float] = {}
    done: list[Cut] = []
    for clip in clips:
        m = measure(clip, src)
        gain = gain_for(m.lufs, m.peak, clip.lufs) if clip.level_as is None else min(gains[clip.level_as], PEAK_CEILING - m.peak)
        gains[clip.id] = gain
        path = render_dir / clip.kind / f"{clip.id}.mp3"
        encode(clip, src, gain, m.samples, path)
        done.append(Cut(clip, path, m, gain))
    return done
