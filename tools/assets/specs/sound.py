"""The game's sound: music per place and the ambience beds, cut and levelled from the bought and CC0 sources. The ids
are roles the page asks for (`app/client/src/sound/mix.ts` holds how loud each plays where), so a re-pick changes only
this file. Every window here was chosen by measurement and waits on the owner's ears (the listening page's verdicts).
"""
from ..clip import Clip, Stem, music

SPICE = "cheryl-mcc-cozy-medieval-folk/Adaptive/The Spice Merchant BPM90"
SPICE_LAYERS = {
    "flute": "The Spice Merchant Layer 1 (Flute & Lute Backing).wav",
    "plucks": "The Spice Merchant Layer 2 (Plucks, Strings).wav",
    "strings": "The Spice Merchant Layer 3 (Strings, Flute).wav",
}
FREESOUND = "sound-library/audio/freesound"
SONNISS = "sonniss-gdc"
MUSIC_LUFS = -20.0


def clips() -> list[Clip]:
    return [
        # The shop plays every layer; the back room keeps only the slow strings, levelled with the shop's gain so it
        # is as much quieter as the missing layers make it.
        music("shop", SPICE, {SPICE_LAYERS[k]: 0.0 for k in ("flute", "plucks", "strings")}, MUSIC_LUFS),
        music("back_room", SPICE, {SPICE_LAYERS["strings"]: 0.0}, MUSIC_LUFS, level_as="shop"),
        # The causeway outside the door, on the title: a whole loop (the pack's OGGs loop without a seam).
        Clip("outside", "music", (Stem("steudler-town-village/OGG/Town_-_Quiet_Country_Village.ogg"),), MUSIC_LUFS),
        # Indoor rain through closed windows (freesound 630425, CC0), the steadiest 30 s.
        Clip("rain", "ambience", (Stem(f"{FREESOUND}/fs-630425.mp3"),), -28.0, start=2.0, dur=30.0, loop_xfade=2.0),
        # Wind in grass, for a day without rain (Sonniss GDC 2019, Ivo Vicic).
        Clip("wind", "ambience", (Stem(f"{SONNISS}/2019/Ivo Vicic - Natural ambiences vol.1/38 Wind in grass_Velebit mountain.WAV"),),
             -30.0, start=69.5, dur=30.0, loop_xfade=2.0),
        # An 18th-century clock (freesound 42139, CC0): eight tick-tock pairs, cut on the measured 0.7924 s period.
        Clip("clock", "ambience", (Stem(f"{FREESOUND}/fs-42139.mp3"),), -30.0, start=0.736, dur=6.339, loop_xfade=0.03),
        # The draught at the back-room door: one gust's swell (Sonniss GDC 2019, Borys Peter).
        Clip("gust", "ambience", (Stem(f"{SONNISS}/2019/Borys Peter - Blowing winds/wind winter open space v2.wav"),),
             -24.0, start=16.0, dur=3.0, fade_in=0.3, fade_out=1.2, once=True),
    ]
