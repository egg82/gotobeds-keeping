"""The game's sound: music per place and the ambience beds, cut and levelled from the bought and CC0 sources. The ids
are roles the page asks for (`app/client/src/sound/mix.ts` holds how loud each plays where), so a re-pick changes only
this file. Every window here was chosen by measurement and waits on the owner's ears (the listening page's verdicts).

Sizes hold a phone's memory budget (`app/client/test/sound/budget.test.ts`): music loops are a whole phrase of 60 s or
less, chosen where the bars after the window sound most like its first bars, and every bed is mono.
"""
from ..clip import Clip, Stem, Window, music

SPICE = "cheryl-mcc-cozy-medieval-folk/Adaptive/The Spice Merchant BPM90"
SPICE_LAYERS = {
    "flute": "The Spice Merchant Layer 1 (Flute & Lute Backing).wav",
    "plucks": "The Spice Merchant Layer 2 (Plucks, Strings).wav",
    "strings": "The Spice Merchant Layer 3 (Strings, Flute).wav",
}
SPICE_PHRASE = Window(start=72.0, dur=42.6667, loop_xfade=0.1)
"""Bars 28-43 of the 64 at 90 BPM (2.667 s a bar)."""
FREESOUND = "sound-library/audio/freesound"
SONNISS = "sonniss-gdc"
MUSIC_LUFS = -20.0
MAX_MUSIC_S = 60.0


def clips() -> list[Clip]:
    return [
        # The shop plays every layer; the back room keeps only the slow strings, levelled with the shop's gain so it
        # is as much quieter as the missing layers make it. One window for both, so they stay in step.
        music("shop", SPICE, {SPICE_LAYERS[k]: 0.0 for k in ("flute", "plucks", "strings")}, MUSIC_LUFS, SPICE_PHRASE),
        music("back_room", SPICE, {SPICE_LAYERS["strings"]: 0.0}, MUSIC_LUFS, SPICE_PHRASE, level_as="shop"),
        # The causeway outside the door, on the title: the sparsest candidate (1.4 onsets a second), whole, since its
        # bars do not fall on an even grid; mono keeps it in budget, and the page plays it quietly.
        Clip("outside", "music", (Stem("steudler-town-village/OGG/Town_-_Hillside_Hamlet.ogg"),), MUSIC_LUFS, channels=1),
        # Indoor rain through closed windows (freesound 630425, CC0), the steadiest 30 s.
        Clip("rain", "ambience", (Stem(f"{FREESOUND}/fs-630425.mp3"),), -28.0, start=2.0, dur=30.0, loop_xfade=2.0, channels=1),
        # Wind in grass, for a day without rain (Sonniss GDC 2019, Ivo Vicic).
        Clip("wind", "ambience", (Stem(f"{SONNISS}/2019/Ivo Vicic - Natural ambiences vol.1/38 Wind in grass_Velebit mountain.WAV"),),
             -30.0, start=69.5, dur=30.0, loop_xfade=2.0, channels=1),
        # An 18th-century clock (freesound 42139, CC0): eight tick-tock pairs, cut on the measured 0.7924 s period.
        Clip("clock", "ambience", (Stem(f"{FREESOUND}/fs-42139.mp3"),), -30.0, start=0.736, dur=6.339, loop_xfade=0.03, channels=1),
        # The draught at the back-room door: one gust's swell (Sonniss GDC 2019, Borys Peter).
        Clip("gust", "ambience", (Stem(f"{SONNISS}/2019/Borys Peter - Blowing winds/wind winter open space v2.wav"),),
             -24.0, start=16.0, dur=3.0, fade_in=0.3, fade_out=1.2, once=True, channels=1),
        # The shop door's bell (freesound 531031, CC0, a pair of brass strikes): the `door` cue plays it, going and coming.
        Clip("door_bell", "ambience", (Stem(f"{FREESOUND}/fs-531031.flac"),),
             -24.0, start=0.0, dur=1.2, fade_in=0.01, fade_out=0.3, once=True, channels=1),
    ]
