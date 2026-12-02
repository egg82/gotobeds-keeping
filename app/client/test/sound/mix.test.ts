// Which loops play how loud where: the back room thins the music, quiets the weather and brings up the clock; the
// weather picks the bed outside; the door's gust plays only going from the shop into the back room.
import assert from 'node:assert/strict';
import { crossing, gainOf, levels } from '../../src/sound/mix';

const shopRain = levels({ place: 'shop', weather: 'rain' });
const backRain = levels({ place: 'back', weather: 'rain' });
assert.equal(shopRain['music/shop'], 0);
assert.equal(shopRain['music/back_room'], null, 'the shop plays the full mix only');
assert.equal(backRain['music/shop'], null, 'the back room drops the full mix');
assert.notEqual(backRain['music/back_room'], null, 'and plays the thinned one');
assert.ok(backRain['ambience/rain']! < shopRain['ambience/rain']!, 'the rain goes quiet through the door');
assert.ok(backRain['ambience/clock']! > shopRain['ambience/clock']!, 'the clock is louder in the back room');
assert.equal(shopRain['ambience/wind'], null, 'a rainy day has rain, not the wind');

const shopFog = levels({ place: 'shop', weather: 'fog' });
assert.equal(shopFog['ambience/rain'], null);
assert.notEqual(shopFog['ambience/wind'], null, 'any day without rain has the wind outside');
assert.notEqual(levels({ place: 'shop', weather: null })['ambience/wind'], null);

assert.ok(Object.values(levels({ place: null, weather: 'rain' })).every((db) => db === null), 'no place, no sound');
const outside = levels({ place: 'outside', weather: null });
assert.deepEqual(Object.entries(outside).filter(([, db]) => db !== null).map(([id]) => id), ['music/outside']);

assert.equal(crossing('shop', 'back'), 'ambience/gust');
assert.equal(crossing('back', 'shop'), null, 'coming back out is quiet');
assert.equal(crossing('outside', 'shop'), null);
assert.equal(crossing(null, 'back'), null);

assert.equal(gainOf(null), 0);
assert.equal(gainOf(0), 1);
assert.ok(Math.abs(gainOf(-20) - 0.1) < 1e-9);
