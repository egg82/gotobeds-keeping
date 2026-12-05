// How loud each sound plays in each place, as data: dB on top of the loudness it was cut to
// (tools/assets/specs/sound.py picks and levels the files; these ids are the roles it cuts). Stepping into the back
// room thins the music to its slow layer, quiets the weather outside and brings the clock up, and the back-room door lets in one
// gust (docs/decisions/presentation.md, "Sound is presentation"). A re-level is a change here; a re-pick is a change in
// the spec.
import { LEVEL_MAX } from '../shell/prefs';
import type { Hearing, Place } from '../shell/stack';

export type Loop = 'music/shop' | 'music/back_room' | 'music/outside' | 'ambience/rain' | 'ambience/wind' | 'ambience/clock';
export type OneShot = 'ambience/gust' | 'ambience/door_bell';

/** `sky` stands for the bed the day's weather picks (SKY). A loop a place leaves out is silent there. */
type Level = Partial<Record<Loop | 'sky', number>>;

/** Both music roles are cut to one loudness, so the causeway's -8 plays it well under the shop's music. */
export const PLACES: Record<Place, Level> = {
  outside: { 'music/outside': -8 },
  shop: { 'music/shop': 0, sky: -4, 'ambience/clock': -14 },
  back: { 'music/back_room': 0, sky: -18, 'ambience/clock': -2 },
};

/** The bed outside the window by the calendar's weather id; any other day has the wind. */
export const SKY: Record<string, Loop> = { rain: 'ambience/rain' };
export const SKY_OTHERWISE: Loop = 'ambience/wind';

/** Played once, at this level, on stepping from the shop into the back room. */
export const THRESHOLD: { sound: OneShot; from: Place; to: Place; db: number } = { sound: 'ambience/gust', from: 'shop', to: 'back', db: 0 };

/** A line's sound cue (a span's `cue`) by name, played once as the slip first shows the line: the shop door's bell as
 * a visitor comes or goes (`door`), the back door's gust as one comes or goes by the back step (`back_door`). */
export const CUE_SHOTS: Record<string, { sound: OneShot; db: number }> = {
  door: { sound: 'ambience/door_bell', db: -4 },
  back_door: { sound: 'ambience/gust', db: -4 },
};

/** The kinds of sound the Settings sliders set, and the kind each sound is in the mix (a field here, never its file name). */
export type Kind = 'music' | 'room' | 'effects';
export const KINDS: readonly Kind[] = ['music', 'room', 'effects'];
export const KIND: Record<Loop | OneShot, Kind> = {
  'music/shop': 'music', 'music/back_room': 'music', 'music/outside': 'music',
  'ambience/rain': 'room', 'ambience/wind': 'room', 'ambience/clock': 'room',
  'ambience/gust': 'effects', 'ambience/door_bell': 'effects',
};

/** Gain in dB per slider step below the top; the step is chosen so the old quiet, medium and loud (positions 60, 80 and
 * 100) are the -14, -7 and 0 dB they always were. Position 0 is silence, not the quietest step. */
const DB_PER_STEP = 0.35;

export function sliderGain(position: number): number {
  return position <= 0 ? 0 : gainOf(-(LEVEL_MAX - position) * DB_PER_STEP);
}

/** The overall gain and each kind's, as the mixer applies them: a sound plays at its level x its kind x the overall. */
export function volumes(p: Record<Kind | 'volume', number>): { overall: number; kinds: Record<Kind, number> } {
  return { overall: sliderGain(p.volume), kinds: { music: sliderGain(p.music), room: sliderGain(p.room), effects: sliderGain(p.effects) } };
}

/** Seconds a change of place takes to fade across. */
export const FADE_S = 1.5;

/** A place left faster than FADE_S: the causeway's tune is gone by the time the counter draws, never under the shop's. */
export const LEAVE_S: Partial<Record<Place, number>> = { outside: 0.4 };

export function fadeFor(from: Place | null): number {
  return (from === null ? undefined : LEAVE_S[from]) ?? FADE_S;
}

export const LOOPS: readonly Loop[] = ['music/shop', 'music/back_room', 'music/outside', 'ambience/rain', 'ambience/wind', 'ambience/clock'];

/** Every loop's level in dB for a hearing; null where it is silent. */
export function levels(hearing: Hearing): Record<Loop, number | null> {
  const out = Object.fromEntries(LOOPS.map((l) => [l, null])) as Record<Loop, number | null>;
  if (hearing.place === null) return out;
  const sky = SKY[hearing.weather ?? ''] ?? SKY_OTHERWISE;
  for (const [key, db] of Object.entries(PLACES[hearing.place]) as [Loop | 'sky', number][]) out[key === 'sky' ? sky : key] = db;
  return out;
}

/** The one-shot a move from one place to another plays, if any. */
export function crossing(from: Place | null, to: Place | null): OneShot | null {
  return from === THRESHOLD.from && to === THRESHOLD.to ? THRESHOLD.sound : null;
}

export function gainOf(db: number | null): number {
  return db === null ? 0 : 10 ** (db / 20);
}
