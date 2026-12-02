// The mixer over a stand-in AudioContext: a loop is fetched once and only when first heard, plays the region the
// manifest names, starts in step with every loop of its length (the full and thinned music line up), and a missing
// file leaves it silent.
import assert from 'node:assert/strict';
import { loopPoints, Mixer, offsetFor, soundUrl } from '../../src/sound/engine';
import { levels } from '../../src/sound/mix';

class Param {
  value = 1;
  ramps: [number, number][] = [];
  cancelScheduledValues(): void { this.ramps = []; }
  setValueAtTime(v: number): void { this.value = v; }
  linearRampToValueAtTime(v: number, at: number): void { this.ramps.push([v, at]); }
}
class Node {
  gain = new Param();
  connect(): void {}
}
class Source extends Node {
  buffer: { duration: number } | null = null;
  loop = false;
  loopStart = 0;
  loopEnd = 0;
  startedAt: [number, number] | null = null;
  start(when = 0, offset = 0): void { this.startedAt = [when, offset]; }
}
class Ctx {
  currentTime = 100;
  destination = {};
  sources: Source[] = [];
  createGain(): Node { return new Node(); }
  createBufferSource(): Source { const s = new Source(); this.sources.push(s); return s; }
  decodeAudioData(bytes: ArrayBuffer): Promise<{ duration: number }> { return Promise.resolve({ duration: bytes.byteLength }); }
}

const fetched: string[] = [];
const LENGTHS: Record<string, number> = { '/assets/music/shop.mp3': 8, '/assets/music/back_room.mp3': 8, '/assets/ambience/rain.mp3': 3, '/assets/ambience/gust.mp3': 2 };
const MANIFEST = { files: [
  { path: 'music/shop.mp3', loop: { start_s: 0.25, length_s: 7.5 } }, { path: 'music/back_room.mp3', loop: { start_s: 0.25, length_s: 7.5 } },
  { path: 'ambience/gust.mp3' },
] };
const fetcher = (url: string): Promise<ArrayBuffer | null> => {
  if (url === '/assets/manifest.json') return Promise.resolve(new TextEncoder().encode(JSON.stringify(MANIFEST)).buffer as ArrayBuffer);
  fetched.push(url);
  const n = LENGTHS[url];
  return Promise.resolve(n === undefined ? null : new ArrayBuffer(n)); // the clock's file is missing
};
const settle = () => new Promise((r) => setTimeout(r, 0));

assert.equal(soundUrl('music/shop'), '/assets/music/shop.mp3');
assert.equal(offsetFor(13, 3, 4), 2);
assert.deepEqual([...loopPoints(MANIFEST)], [['music/shop.mp3', { start: 0.25, length: 7.5 }], ['music/back_room.mp3', { start: 0.25, length: 7.5 }]]);
assert.equal(loopPoints({ files: 'nope' }).size, 0);
assert.equal(loopPoints(null).size, 0);

const ctx = new Ctx();
const mixer = new Mixer(ctx as unknown as AudioContext, fetcher); // a stand-in context -- node has no Web Audio
mixer.set(levels({ place: 'shop', weather: 'rain' }));
await settle();
assert.deepEqual(fetched.sort(), ['/assets/ambience/clock.mp3', '/assets/ambience/rain.mp3', '/assets/music/shop.mp3'], 'only what the shop plays is fetched');
assert.equal(ctx.sources.length, 2, 'the missing clock starts nothing and throws nothing');
assert.ok(ctx.sources.every((s) => s.loop));
const shop = ctx.sources.find((s) => s.buffer?.duration === 8)!;
assert.deepEqual([shop.loopStart, shop.loopEnd, shop.startedAt], [0.25, 7.75, [100, 0.25]], 'the music loops the manifest\'s region');
const rain = ctx.sources.find((s) => s.buffer?.duration === 3)!;
assert.deepEqual([rain.loopStart, rain.loopEnd], [0, 3], 'a file the manifest gives no loop loops whole');

ctx.currentTime = 111;
mixer.set(levels({ place: 'back', weather: 'rain' }));
await settle();
const thinned = ctx.sources.find((s) => s.buffer?.duration === 8 && s !== shop)!;
assert.deepEqual(thinned.startedAt, [111, 0.25 + 3.5], 'the thinned mix starts where the full one has got to');
assert.equal(fetched.filter((u) => u.endsWith('clock.mp3')).length, 1, 'a missing file is asked for once');
assert.equal(fetched.filter((u) => u.endsWith('rain.mp3')).length, 1, 'a playing loop is never fetched again');

await mixer.play('ambience/gust', 0);
const gust = ctx.sources.at(-1)!;
assert.equal(gust.buffer?.duration, 2);
assert.equal(gust.loop, false, 'the gust plays once');
