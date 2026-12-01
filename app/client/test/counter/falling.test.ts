// The window's falling snow and rain: the look each weather id has, and where the flecks are at a tick.
import assert from 'node:assert/strict';
import { layerAt, layersOf, lookOf } from '../../src/counter/room/falling';

assert.equal(lookOf('snow')?.kind, 'snow');
assert.equal(lookOf('rain')?.kind, 'rain');
for (const none of [null, 'fog', 'hail', '']) assert.equal(lookOf(none), null, `${String(none)} falls nothing`);

const W = 64;
const H = 48;
for (const id of ['snow', 'rain']) {
  const look = lookOf(id)!;
  for (let layer = 0; layer < layersOf(look); layer++) {
    const now = layerAt(look, layer, W, H, 5000);
    assert.ok(now.length > 5, `${id} layer ${layer} has flecks`);
    for (const f of now) {
      assert.ok(Number.isInteger(f.x) && Number.isInteger(f.y), 'whole pixels');
      assert.ok(f.x >= 0 && f.x < W && f.y >= 0 && f.y < H, 'inside the view');
      assert.ok(f.size === 1 || f.size === 2);
    }
    assert.deepEqual(layerAt(look, layer, W, H, 5000), now, 'a tick is a pure function');
  }
}

const snow = lookOf('snow')!;
assert.equal(layersOf(snow), 3);
assert.equal(layersOf(lookOf('rain')!), 1);

// Time moves flecks down; a layer wraps rather than empties.
const before = layerAt(snow, 1, W, H, 1000);
const after = layerAt(snow, 1, W, H, 1400);
assert.notDeepEqual(before, after, 'the snow falls');
assert.ok(Math.abs(before.length - after.length) <= 3, 'the count holds as flecks wrap');
const rain = lookOf('rain')!;
const drop = layerAt(rain, 0, W, H, 0);
const later = layerAt(rain, 0, W, H, 100);
assert.ok(drop.length > 0 && later.length > 0);
assert.ok(rain.fall[0]! > snow.fall[2]!, 'rain falls faster than snow');
assert.ok(rain.dx > 0 && rain.dy > rain.dx, 'streaks slant');
assert.notDeepEqual(layerAt(snow, 0, W, H, 3000), layerAt(snow, 1, W, H, 3000), 'layers differ');
assert.equal(layerAt(snow, 0, 0, 0, 0).length, 0, 'no view, no flecks');
