// The season and the weather as the window and the pages carry them, from the calendar's ids on the day (explicit
// fields, never the wall clock or a roll). A season picks the fen props' set and the sill's piece; weather thickens the
// fog and dims the light. Ids the page does not know draw the plain window.
import type { DayFacts } from '../facts';

export interface Sky {
  season: string | null;
  weather: string | null;
}

export const SEASONS: Record<string, string> = { winter: 'Winter', thaw: 'Thaw', green: 'Green', harvest: 'Harvest' };

/** The cut set's suffix on the fen props a season has its own colours for; the thaw uses the plain ones. */
const PROP_SET: Record<string, string> = { winter: '_winter', green: '_green', harvest: '_harvest' };

/** What a kind of weather adds to the hour's fog, and what it takes off the light. */
const WEATHER: Record<string, { fog: number; light: number }> = {
  fog: { fog: 0.32, light: 0.94 },
  rain: { fog: 0.18, light: 0.82 },
  snow: { fog: 0.14, light: 1.04 },
};

export function skyOf(day: Pick<DayFacts, 'season' | 'weather'> | null): Sky {
  return { season: day?.season ?? null, weather: day?.weather ?? null };
}

/** The sprite id of a fen prop in the season's set. */
export function propId(id: string, sky: Sky): string {
  return `${id}${PROP_SET[sky.season ?? ''] ?? ''}`;
}

/** The seasons that set a piece on the window's sill. Winter sets none: its only piece was a snowman's head, and a
 * face at the window is the horror's to withhold. */
const SILLS = new Set(['thaw', 'green', 'harvest']);

/** The piece standing on the window's sill, or null when the season sets none or is unknown. */
export function sillOf(sky: Sky): string | null {
  return sky.season !== null && SILLS.has(sky.season) ? `sill_${sky.season}` : null;
}

/** The hour's fog and light after the weather, each kept in 0 to 1. */
export function weathered(fog: number, light: number, sky: Sky): { fog: number; light: number } {
  const w = WEATHER[sky.weather ?? ''];
  if (w === undefined) return { fog, light };
  return { fog: Math.min(1, fog + w.fog), light: Math.max(0, light * w.light) };
}

const WEATHER_NAMES: Record<string, string> = { fog: 'fog', rain: 'rain', snow: 'snow' };

/** "Winter · snow" for a calendar page; null when the day names no season the page knows. */
export function skyText(sky: Sky): string | null {
  const season = SEASONS[sky.season ?? ''];
  if (season === undefined) return null;
  const weather = WEATHER_NAMES[sky.weather ?? ''];
  return weather === undefined ? season : `${season} · ${weather}`;
}
