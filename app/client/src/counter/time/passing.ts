// The shop's line for days gone by: the content's own (a chapter skip's) when the command brought one, else one for a
// single day passed and one for more. It reads at the counter as an ordinary line, once the morning is up.
import type { DayView, LineView, PlaceView } from '../../api';

export const SHOP_LINES = {
  one: 'The candle burns down and is changed. Morning comes in grey.',
  several: 'The candle is changed more than once. The fog stays on the lane the whole while.',
} as const;

/** The line by the count of days that passed. */
export function shopLine(passed: DayView[]): string {
  return passed.length === 1 ? SHOP_LINES.one : SHOP_LINES.several;
}


/** The line for `passed` days when the place's own lines hold no shop line of theirs; null when no day passed. */
export function daysLine(place: PlaceView): LineView | null {
  if (place.passed.length === 0 || place.said.some((s) => s.line.speaker.kind === 'shop')) return null;
  return { id: 'days_passed', speaker: { kind: 'shop', id: null, name: null }, mood: 'neutral', spans: [{ text: shopLine(place.passed), points_at: [], cue: null }], figures: [] };
}
