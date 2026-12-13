// The day smoke's loose end leaves the corner of its tile facing away from the bundle's centre, so its box overlaps no thread
// and no label wherever the herb sits. Measured on a model of the layout in forgetting.css (iu units, a tile 20 across, a
// label under the tile past the 9-unit gap kept for the end, a thread between tile centres); the same check run on the old
// lower-left placement must go red.
import assert from 'node:assert/strict';
import type { ForgettingView } from '../../src/api';
import { cornerOf } from '../../src/forgetting/draw/loose';
import bellsJson from './fixtures/bells_sickroom.json';
import wilfJson from './fixtures/wilf_sickroom.json';

type Box = { x0: number; y0: number; x1: number; y1: number };
const TILE = 20;
const END = { w: 8, h: 10 };
const THREAD = 1.25; // half the thread's stroke
const LABEL = { x0: -12, x1: TILE + 12, y0: TILE + 9, y1: TILE + 40 }; // wider than any tile, from the foot of the gap

/** The end's box in tile-local units for a corner, as the stylesheet anchors it (1 inside the tile's padding edge, running outward). */
function endBox(corner: string): Box {
  const ax = corner.endsWith('left') ? 1 : TILE - 1;
  const ay = corner.startsWith('top') ? 1 : TILE - 1;
  const [x0, x1] = corner.endsWith('left') ? [ax - END.w, ax] : [ax, ax + END.w];
  const [y0, y1] = [ay, ay + END.h];
  return { x0, y0, x1, y1 };
}

/** The old placement: from the lower left, 4% in and 2 up from the foot. */
const OLD: Box = { x0: 0.04 * TILE, y0: TILE - 2, x1: 0.04 * TILE + END.w, y1: TILE - 2 + END.h };

function hits(a: Box, b: Box): boolean {
  return a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
}

/** Whether a thread of half-width `THREAD` from `p` to `q` crosses `box` (sampled along its length). */
function crosses(box: Box, p: [number, number], q: [number, number]): boolean {
  for (let i = 0; i <= 200; i++) {
    const [x, y] = [p[0] + ((q[0] - p[0]) * i) / 200, p[1] + ((q[1] - p[1]) * i) / 200];
    if (x > box.x0 - THREAD && x < box.x1 + THREAD && y > box.y0 - THREAD && y < box.y1 + THREAD) return true;
  }
  return false;
}

/** What the end of `id` runs into when its box is `box` (tile-local): another thread, or its label. */
function clashes(table: ForgettingView, id: string, box: Box, width: number): string[] {
  const iu = 2;
  const centre = (h: { x: number; y: number }): [number, number] => [(h.x / 100) * width / iu, (h.y * 16) / iu];
  const me = table.herbs.find((h) => h.id === id);
  assert.ok(me !== undefined);
  const [cx, cy] = centre(me);
  const at = (b: Box): Box => ({ x0: b.x0 + cx - TILE / 2, x1: b.x1 + cx - TILE / 2, y0: b.y0 + cy - TILE / 2, y1: b.y1 + cy - TILE / 2 });
  const found: string[] = [];
  if (hits(box, LABEL)) found.push('label');
  for (const tie of table.ties) {
    const [a, b] = tie.herbs.map((n) => table.herbs.find((h) => h.id === n));
    assert.ok(a !== undefined && b !== undefined);
    if (crosses(at(box), centre(a), centre(b))) found.push(`thread ${tie.herbs.join('-')}`);
  }
  return found;
}

for (const [name, table] of [['wilf', wilfJson], ['bells', bellsJson]] as const) {
  for (const width of [340, 448]) {
    for (const herb of (table as ForgettingView).herbs) {
      const corner = cornerOf(table as ForgettingView, herb.id);
      assert.deepEqual(clashes(table as ForgettingView, herb.id, endBox(corner), width), [], `${name} ${herb.id} at ${width} (${corner})`);
    }
  }
}

assert.equal(cornerOf(wilfJson as ForgettingView, 'sage'), 'top-right', 'the apex herb: down from the top-right corner, beside its smoke');
assert.equal(cornerOf(wilfJson as ForgettingView, 'rosemary'), 'bottom-left');
assert.equal(cornerOf(bellsJson as ForgettingView, 'sage'), 'top-left');
assert.equal(cornerOf(bellsJson as ForgettingView, 'myrtle'), 'bottom-right', 'a thread runs along its row to the right: the end hangs from the foot');
// the header rule sits above the top row's tiles: no end may start above its tile's top edge
for (const table of [wilfJson, bellsJson] as ForgettingView[]) {
  for (const herb of table.herbs) assert.ok(endBox(cornerOf(table, herb.id)).y0 >= 0, `${herb.id}'s end stays below its tile's top edge`);
}
const RISING: Box = { x0: TILE - 1, y0: 1 - END.h, x1: TILE - 1 + END.w, y1: 1 };
assert.ok(RISING.y0 < 0, 'the old end rising from a top corner starts above the tile and goes red');
assert.ok(clashes(wilfJson as ForgettingView, 'sage', OLD, 448).length > 0, 'the old lower-left end on Wilf\'s sage goes red');
