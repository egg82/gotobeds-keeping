// The hour as the room carries it: the candle burning down, the light going and the fog thickening through the day, from
// the slot and the hours left in it (explicit fields), never the wall clock. Five stages, after the mock-up's.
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
