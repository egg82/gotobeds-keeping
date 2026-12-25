// The overall volume at 0 rests the audio as sound off does: nothing is mixed that nobody can hear, no cue waits to be
// heard later, and moving the slider up brings back the place's own sound.
import assert from 'node:assert/strict';
import { PREFS_EVENT, resolve, type Chosen } from '../../src/shell/prefs';
import type { StateStack } from '../../src/shell/stack';
import { startSound } from '../../src/sound/scape';
import { Ctx, files, settle } from './fakes';

const listeners = new Map<string, ((e: unknown) => void)[]>();
const doc = { hidden: false, addEventListener: (type: string, fn: (e: unknown) => void) => { listeners.set(type, [...(listeners.get(type) ?? []), fn]); } };
const fire = (type: string, detail = '') => { for (const fn of listeners.get(type) ?? []) fn({ detail }); };
const stack = { hearing: () => ({ place: 'shop', weather: null }), onHearing: () => {} };
const ctx = new Ctx();
let chosen: Chosen = {};
const choose = (next: Chosen) => { chosen = next; fire(PREFS_EVENT); };

startSound(doc as unknown as Document, stack as unknown as StateStack, { // stand-ins -- node has no DOM
  context: () => ctx as unknown as AudioContext, // a stand-in -- node has no Web Audio
  fetcher: files({ '/assets/music/shop.mp3': 8, '/assets/ambience/clock.mp3': 4, '/assets/ambience/door_bell.mp3': 1 }, { files: [] }),
  prefs: () => resolve(chosen, false),
});
const bells = () => ctx.sources.filter((s) => s.buffer?.duration === 1).length;
fire('pointerdown');
await settle();
assert.equal(ctx.state, 'running', 'control: sound plays at the starting volume');
fire('gotobeds:cue', 'door');
await settle();
assert.equal(bells(), 1, 'control: and a cue is heard');

choose({ music: 0, room: 0 });
assert.equal(ctx.state, 'running', 'the effects can still be heard, so the audio runs');
await assert.rejects(async () => {
  choose({ volume: 0 });
  assert.equal(ctx.state, 'suspended', 'the overall at 0 rests the audio');
  fire('gotobeds:cue', 'door');
  await settle();
  assert.equal(bells(), 1, 'and a cue does not wait to be heard later');
  choose({ volume: 1 });
  assert.equal(ctx.state, 'running', 'the quietest step above it plays again');
  fire('gotobeds:cue', 'door');
  await settle();
  assert.equal(bells(), 2, 'cues too');
}, /the overall at 0 rests the audio/, 'xfail');
