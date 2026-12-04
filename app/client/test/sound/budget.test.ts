// A phone's memory budget for the sound: what any one place holds decoded (its loops and, in the back room, the door's
// gust), and what a crossing holds while both places' loops fade across, must stay under 48 MB. A decoded second costs
// 4 bytes a channel at the 48 kHz a phone's audio runs at. Sizes are captured from the real cut set
// (fixtures/capture.py); a plant of the old 171 s stereo mixes proves the check can fail.
import assert from 'node:assert/strict';
import type { Place } from '../../src/shell/stack';
import { CUE_SHOTS, levels, THRESHOLD } from '../../src/sound/mix';
import sizes from './fixtures/sizes.json';

type Sizes = Record<string, { seconds: number; channels: number }>;
const BUDGET = 48 * 1024 * 1024;
const RATE = 48000;
const WEATHERS = ['rain', null];

function held(place: Place, weather: string | null): Set<string> {
  const ids = new Set(Object.entries(levels({ place, weather })).filter(([, db]) => db !== null).map(([id]) => id));
  if (place === THRESHOLD.to) ids.add(THRESHOLD.sound);
  if (place === 'shop') for (const cue of Object.values(CUE_SHOTS)) ids.add(cue.sound);
  return ids;
}

function bytes(ids: Set<string>, table: Sizes): number {
  let total = 0;
  for (const id of ids) {
    const s = table[id];
    assert.ok(s !== undefined, `${id} has no captured size`);
    total += s.seconds * RATE * s.channels * 4;
  }
  return total;
}

/** The largest any place or crossing holds, and where. */
function worst(table: Sizes): [number, string] {
  let most: [number, string] = [0, ''];
  const crossings: [Place, Place][] = [['outside', 'shop'], ['shop', 'back'], ['back', 'shop'], ['shop', 'outside']];
  for (const weather of WEATHERS) {
    for (const place of ['outside', 'shop', 'back'] as Place[]) {
      const b = bytes(held(place, weather), table);
      if (b > most[0]) most = [b, `${place}/${weather}`];
    }
    for (const [from, to] of crossings) {
      const b = bytes(new Set([...held(from, weather), ...held(to, weather)]), table);
      if (b > most[0]) most = [b, `${from}->${to}/${weather}`];
    }
  }
  return most;
}

const [real, where] = worst(sizes);
assert.ok(real <= BUDGET, `${where} decodes to ${(real / 2 ** 20).toFixed(1)} MB, over the 48 MB budget`);
const planted: Sizes = { ...sizes, 'music/shop': { seconds: 171.17, channels: 2 }, 'music/back_room': { seconds: 171.17, channels: 2 } };
assert.ok(worst(planted)[0] > BUDGET, 'control: the old full-length stereo mixes break the budget');
