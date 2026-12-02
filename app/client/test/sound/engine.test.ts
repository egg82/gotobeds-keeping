// The mixer over a stand-in AudioContext: a loop is fetched when first heard, plays the region the manifest names,
// starts in step with every loop of its length (the full and thinned music line up), is stopped and dropped once it
// has faded out, and a missing file leaves it silent.
import assert from 'node:assert/strict';
import { loopPoints, Mixer, offsetFor, soundUrl } from '../../src/sound/engine';
import { levels } from '../../src/sound/mix';
import { Ctx, files, held, settle } from './fakes';

const MANIFEST = { files: [
  { path: 'music/shop.mp3', loop: { start_s: 0.25, length_s: 7.5 } }, { path: 'music/back_room.mp3', loop: { start_s: 0.25, length_s: 7.5 } },
  { path: 'ambience/gust.mp3' },
] };
const fetched: string[] = [];
const fetcher = files({ '/assets/music/shop.mp3': 8, '/assets/music/back_room.mp3': 8, '/assets/ambience/rain.mp3': 3, '/assets/ambience/gust.mp3': 2 }, MANIFEST, fetched);

assert.equal(soundUrl('music/shop'), '/assets/music/shop.mp3');
assert.equal(offsetFor(13, 3, 4), 2);
assert.deepEqual([...loopPoints(MANIFEST)], [['music/shop.mp3', { start: 0.25, length: 7.5 }], ['music/back_room.mp3', { start: 0.25, length: 7.5 }]]);
assert.equal(loopPoints({ files: 'nope' }).size, 0);
assert.equal(loopPoints(null).size, 0);

const ctx = new Ctx();
const fades = held();
const mixer = new Mixer(ctx as unknown as AudioContext, fetcher, fades.later); // a stand-in context -- node has no Web Audio
mixer.set(levels({ place: 'shop', weather: 'rain' }));
await settle();
assert.deepEqual(fetched.sort(), ['/assets/ambience/clock.mp3', '/assets/ambience/rain.mp3', '/assets/music/shop.mp3'], 'only what the shop plays is fetched');
assert.equal(ctx.sources.length, 2, 'the missing clock starts nothing and throws nothing');
const shop = ctx.sources.find((s) => s.buffer?.duration === 8)!;
assert.deepEqual([shop.loop, shop.loopStart, shop.loopEnd, shop.startedAt], [true, 0.25, 7.75, [100, 0.25]], 'the music loops the manifest\'s region');
const rain = ctx.sources.find((s) => s.buffer?.duration === 3)!;
assert.deepEqual([rain.loopStart, rain.loopEnd], [0, 3], 'a file the manifest gives no loop loops whole');

ctx.currentTime = 111;
mixer.set(levels({ place: 'back', weather: 'rain' }));
await settle();
const thinned = ctx.sources.find((s) => s.buffer?.duration === 8 && s !== shop)!;
assert.deepEqual(thinned.startedAt, [111, 0.25 + 3.5], 'the thinned mix starts where the full one has got to');
assert.deepEqual(mixer.held().sort(), ['ambience/clock', 'ambience/rain', 'music/back_room', 'music/shop'], 'both mixes while fading across');
assert.equal(shop.stopped, false);
fades.run();
assert.equal(shop.stopped, true, 'the full mix stops once faded out');
assert.deepEqual(mixer.held().sort(), ['ambience/clock', 'ambience/rain', 'music/back_room'], 'and its buffer is dropped');
assert.equal(rain.stopped, false, 'a loop both places play keeps playing');
assert.equal(fetched.filter((u) => u.endsWith('clock.mp3')).length, 1, 'a missing file is asked for once per place');

mixer.set(levels({ place: 'shop', weather: 'rain' }));
mixer.set(levels({ place: 'back', weather: 'rain' })); // back again before the fade ended
fades.run();
await settle();
assert.equal(thinned.stopped, false, 'a loop heard again before its fade ended is kept');
assert.ok(mixer.held().includes('music/back_room'));

await mixer.play('ambience/gust', 0);
const gust = ctx.sources.at(-1)!;
assert.deepEqual([gust.buffer?.duration, gust.loop], [2, false], 'the gust plays once');
assert.ok(!mixer.held().includes('ambience/gust' as never), 'and is not held');
