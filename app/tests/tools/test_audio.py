"""The sound cut: the filter graph, the levelling rule, and a real ffmpeg run over generated tones (never the packs).
ffmpeg is the one imageio-ffmpeg ships (requirements-dev.txt), so CI runs it like a laptop does."""
import importlib
import json
import math
import re
import struct
import subprocess
import wave
from pathlib import Path

import pytest

from assets import audio, cut, manifest
from assets.clip import Clip, Stem
from assets.source import MissingSource
from assets.specs import all_clips

FFMPEG: str = getattr(importlib.import_module("imageio_ffmpeg"), "get_ffmpeg_exe")()
MIX = Path(__file__).resolve().parents[2] / "client" / "src" / "sound" / "mix.ts"


def tone(path: Path, seconds: float, amp: float, hz: float = 440.0, rate: int = 44100) -> str:
    """A stereo sine, or a sweep from 200 Hz rising 400 Hz a second when hz is 0 (no two stretches alike); amp 0 writes
    digital silence."""
    path.parent.mkdir(parents=True, exist_ok=True)
    def phase(t: float) -> float:
        return 200 * t + 200 * t * t if hz == 0 else hz * t

    frames = b"".join(struct.pack("<hh", s, s) for s in (int(amp * 32767 * math.sin(2 * math.pi * phase(k / rate))) for k in range(int(seconds * rate))))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)
    return path.name


def loudness(path: Path) -> float:
    err = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(path), "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(json.loads(err[err.rindex("{"): err.rindex("}") + 1])["input_i"])


def seconds(path: Path) -> float:
    out = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True).stderr
    h, m, s = re.findall(r"time=(\d+):(\d+):([\d.]+)", out)[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


def pcm(path: Path) -> list[int]:
    """The decoded left channel at 44.1 kHz, as ffmpeg decodes it."""
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "44100", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return list(struct.unpack(f"<{len(raw) // 2}h", raw))


def similar(a: list[int], b: list[int]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))


@pytest.fixture(autouse=True)
def ffmpeg(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FFMPEG", FFMPEG)


def test_a_loop_crossfades_its_end_into_its_start() -> None:
    clip = Clip("rain", "ambience", (Stem("r.wav"),), -28.0, start=2.0, dur=30.0, loop_xfade=2.0)
    g = audio.graph(clip, "volume=1dB")
    assert "atrim=start=4:end=32" in g, "the body runs from start + crossfade to start + duration"
    assert "atrim=start=32:end=34" in g and "afade=t=out:st=0:d=2:curve=qsin" in g, "the tail past the window fades out"
    assert "atrim=start=2:end=4" in g and "afade=t=in:st=0:d=2:curve=qsin" in g, "the window's head fades in under it"
    assert g.endswith("[w]volume=1dB[out]")
    wrapped = audio.graph(clip, "volume=1dB", wrap=44100)
    assert "[f1]atrim=start_sample=33075," in wrapped and "[f3]atrim=end_sample=11025," in wrapped, "a quarter second each side"
    assert wrapped.endswith("[pre][f2][post]concat=n=3:v=0:a=1[pd];[pd]volume=1dB[out]"), "the loop is wrapped before the gain"


def test_stems_are_mixed_at_their_gains_and_a_window_or_fade_needs_a_duration() -> None:
    clip = Clip("shop", "music", (Stem("a.wav", -3.0), Stem("b.wav")), -20.0)
    g = audio.graph(clip, "anull")
    assert "[0:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=-3dB[s0]" in g
    assert "[s0][s1]amix=inputs=2:normalize=0:duration=longest[m]" in g and "[m]anull[w]" in g
    with pytest.raises(ValueError, match="needs a duration"):
        audio.graph(Clip("x", "k", (Stem("a.wav"),), -20.0, loop_xfade=1.0), "anull")
    with pytest.raises(ValueError, match="needs a duration"):
        audio.graph(Clip("x", "k", (Stem("a.wav"),), -20.0, fade_out=1.0), "anull")


def test_the_gain_reaches_the_target_unless_the_peak_would_pass_minus_one() -> None:
    assert audio.gain_for(-30.0, -12.0, -20.0) == 10.0
    assert audio.gain_for(-30.0, -6.0, -20.0) == 5.0, "a loud peak caps the gain at -1 dBTP"
    assert audio.gain_for(-14.0, -1.0, -20.0) == -6.0


def test_a_cut_is_levelled_looped_and_listed(tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    tone(packs / "full.wav", 1.6, 0.3, hz=0)
    tone(packs / "half.wav", 1.5, 0.15, hz=660.0)
    clips = [
        Clip("bed", "ambience", (Stem("full.wav"),), -23.0, start=0.2, dur=1.0, loop_xfade=0.3),
        Clip("thin", "ambience", (Stem("half.wav"),), -23.0, level_as="bed"),
        Clip("once", "ambience", (Stem("half.wav"),), -23.0, dur=1.0, fade_out=0.5, once=True, channels=1),
    ]
    cut.run(packs, out, cuts=[], clips=clips)
    bed, thin, once = out / "ambience/bed.mp3", out / "ambience/thin.mp3", out / "ambience/once.mp3"
    assert abs(loudness(bed) - -23.0) < 1.0
    assert loudness(thin) < loudness(bed) - 4.0, "a clip levelled as another keeps its own stems' difference"
    files = {f["path"]: f for f in json.loads((out / manifest.NAME).read_text())["files"]}
    assert sorted(files) == ["ambience/bed.mp3", "ambience/once.mp3", "ambience/thin.mp3"]
    assert files["ambience/bed.mp3"]["loop"] == {"start_s": audio.PAD_S, "length_s": 1.0}, "a loop is as long as its window"
    assert files["ambience/thin.mp3"]["loop"] == {"start_s": audio.PAD_S, "length_s": 1.5}
    assert "loop" not in files["ambience/once.mp3"] and abs(seconds(once) - 1.0) < 0.06, "a one-shot is not padded"
    assert files["ambience/once.mp3"]["channels"] == 1 and files["ambience/once.mp3"]["seconds"] == 1.0
    assert files["ambience/bed.mp3"]["channels"] == 2 and files["ambience/bed.mp3"]["seconds"] == 1.0 + 2 * audio.PAD_S
    assert abs(seconds(bed) - (1.0 + 2 * audio.PAD_S)) < 0.06, "a loop carries its padding on both sides"
    s, pad, n = pcm(bed), round(audio.PAD_S * 44100), 44100
    assert similar(s[:pad], s[n:n + pad]) > 0.9, "the padding before is the loop's own end"
    assert similar(s[n + pad:n + 2 * pad], s[pad:2 * pad]) > 0.9, "the padding after is the loop's own start"
    assert similar(s[:pad], s[pad:2 * pad]) < 0.5, "control: two different stretches of the noise do not match"


def test_silence_is_refused_rather_than_measured_and_a_missing_stem_writes_nothing(tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    tone(packs / "quiet.wav", 1.0, 0.0)
    with pytest.raises(audio.MeasureFailed):
        cut.run(packs, out, cuts=[], clips=[Clip("q", "ambience", (Stem("quiet.wav"),), -23.0)])
    with pytest.raises(MissingSource, match="'lost'"):
        cut.run(packs, out, cuts=[], clips=[Clip("lost", "ambience", (Stem("absent.wav"),), -23.0)])
    assert not out.exists()


def test_the_page_asks_for_exactly_the_sounds_the_spec_cuts() -> None:
    asked = set(re.findall(r"'((?:music|ambience)/[a-z_]+)'", MIX.read_text(encoding="utf-8")))
    cut_ids = {f"{c.kind}/{c.id}" for c in all_clips()}
    assert asked, "mix.ts names no sound: the pattern no longer matches it"
    assert asked == cut_ids


def test_the_spec_keeps_beds_mono_and_the_two_music_mixes_on_one_window() -> None:
    clips = {c.id: c for c in all_clips()}
    assert all(c.channels == 1 for c in clips.values() if c.kind == "ambience"), "a bed or the gust in stereo doubles its memory"
    shop, back = clips["shop"], clips["back_room"]
    assert (shop.start, shop.dur, shop.loop_xfade) == (back.start, back.dur, back.loop_xfade), "the mixes must stay in step"
    assert shop.dur is not None and shop.dur <= 60.0, "a music loop is a phrase of 60 s or less"
