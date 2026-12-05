// The hour as the room carries it: the candle burning down, the light going and the fog thickening through the day, from
// the slot and the hours left in it (explicit fields), never the wall clock. Five stages, after the mock-up's.
import type { LineView } from '../../api';
import type { SlotFacts } from '../facts';

export interface Hour {
  /** 0 early morning, 1 late morning, 2 early afternoon, 3 late afternoon, 4 night. */
  stage: number;
  /** How thick the window's fog is, 0 to 1. */
  fog: number;
  /** The view's brightness, 1 at full daylight. */
  light: number;
  /** The candle strip burning now (the cut set's anim/candle_<n>). */
  candle: string;
  dusk: boolean;
}

const FOG = [0.22, 0.38, 0.56, 0.74, 0.88];
const LIGHT = [1, 0.96, 0.86, 0.66, 0.46];
const CANDLE = [0, 0, 1, 2, 3];

/** A slot's first half runs while at least this many of its hours are left. */
const FIRST_HALF_FROM = 3;

/** The stage a slot is at; with no save to draw from, the late morning. */
export function stageOf(slot: SlotFacts | null): number {
  if (slot === null) return 1;
  const late = slot.closed || slot.hoursLeft < FIRST_HALF_FROM ? 1 : 0;
  if (slot.id === 'morning') return late;
  if (slot.id === 'afternoon') return 2 + late;
  if (slot.id === 'night') return 4;
  return 1;
}

/** What each step of sleep spent adds: the shop looks later at every hour (the candle lit earlier and burnt lower, the
 * window darker and foggier) while the stage, the scene clock, stays where the slot puts it. */
const BAND_LIGHT = 0.07;
const BAND_FOG = 0.04;
const LAST_CANDLE = 3;

export type Light = NonNullable<LineView['light']>;

/** The hour a scene line's `light` names, in place of the slot's: first light, the dark at four in the morning, dusk,
 * and a lamp-lit night. */
const LIGHTS: Record<Light, Hour> = {
  dawn: { stage: 0, fog: 0.3, light: 0.82, candle: 'candle_0', dusk: false },
  four_am: { stage: 4, fog: 0.8, light: 0.34, candle: 'candle_3', dusk: true },
  dusk: { stage: 3, fog: 0.6, light: 0.66, candle: 'candle_2', dusk: true },
  lamp: { stage: 4, fog: 0.7, light: 0.46, candle: 'candle_3', dusk: true },
};

export function lightHour(light: Light): Hour {
  return LIGHTS[light];
}

export function hourOf(slot: SlotFacts | null): Hour {
  const stage = stageOf(slot);
  const band = slot?.sleepBand ?? 0;
  return {
    stage,
    fog: Math.min(1, (FOG[stage] ?? 0.38) + band * BAND_FOG),
    light: Math.max(0, (LIGHT[stage] ?? 1) - band * BAND_LIGHT),
    candle: `candle_${Math.min(LAST_CANDLE, (CANDLE[stage] ?? 0) + band)}`,
    dusk: stage >= 3,
  };
}

/** Where the shop stands in time: the day's number and the slot, both fields of the state. */
export interface When {
  day: { number: number };
  slot: SlotFacts;
}

/** What a command's move through time looks like at the counter: a `night` when the day after it is later than the day
 * before (whatever the gap), a `shift` when only the slot changed, else `none`. `depth` is how dark the counter goes. */
export interface Passage {
  kind: 'night' | 'shift' | 'none';
  from: Hour;
  to: Hour;
  depth: number;
}

const NIGHT_DEPTH = 0.94;
/** A shift is at least this dark, and darker by the light lost or gained between the two hours. */
const SHIFT_DEPTH = 0.2;
const SHIFT_MAX = 0.6;

export function passageOf(before: When | null, after: When): Passage {
  const from = hourOf(before?.slot ?? null);
  const to = hourOf(after.slot);
  const none = { kind: 'none' as const, from, to, depth: 0 };
  if (before === null) return none;
  if (after.day.number > before.day.number) return { kind: 'night', from, to, depth: NIGHT_DEPTH };
  if (after.day.number === before.day.number && after.slot.id !== before.slot.id) {
    return { kind: 'shift', from, to, depth: Math.min(SHIFT_MAX, SHIFT_DEPTH + Math.abs(from.light - to.light)) };
  }
  return none;
}

/** How long each part of a passage runs, in seconds: the dark falls, holds, and the morning comes up. A night is the
 * same length whatever the gap (the owner reads days, not leaves); a shift is brief. */
export const TIMING = {
  night: { fall: 0.45, hold: 0.3, rise: 0.75 },
  shift: { fall: 0.3, hold: 0.1, rise: 0.45 },
} as const;

export function lengthOf(kind: 'night' | 'shift'): number {
  const t = TIMING[kind];
  return t.fall + t.hold + t.rise;
}
