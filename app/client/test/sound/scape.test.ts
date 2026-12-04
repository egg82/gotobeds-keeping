// The sound through the real stack: nothing plays before the first gesture and no prompt is shown; the causeway's tune
// is gone within its short fade when the title gives way to the counter, and the shop's own music starts; a line's door
// cue plays the door bell and a back_door cue the gust.
import assert from 'node:assert/strict';
import { resolve } from '../../src/shell/prefs';
import { StateStack, type Hearing, type PageState } from '../../src/shell/stack';
import { startSound } from '../../src/sound/scape';
import { Ctx, files, held, settle } from './fakes';

class FakeElement {
  hidden = false;
  className = '';
  children: FakeElement[] = [];
  readonly ownerDocument = { createElement: () => new FakeElement() };
  append(child: FakeElement): void { this.children.push(child); }
  remove(): void {}
}
const listeners = new Map<string, (() => void)[]>();
const doc = {
  hidden: false,
  addEventListener: (type: string, fn: () => void) => { listeners.set(type, [...(listeners.get(type) ?? []), fn]); },
};
const fire = (type: string) => { for (const fn of listeners.get(type) ?? []) fn(); };
const at = (hearing: Partial<Hearing>): PageState => ({ covers: true, enter: () => {}, exit: () => {}, hearing: () => hearing });

const contexts: Ctx[] = [];
const fades = held();
const stack = new StateStack(new FakeElement() as unknown as HTMLElement); // a fake DOM node -- node has no DOM
startSound(doc as unknown as Document, stack, { // a stand-in document -- node has no DOM
  context: () => { const c = new Ctx(); contexts.push(c); return c as unknown as AudioContext; }, // a stand-in -- node has no Web Audio
  fetcher: files({ '/assets/music/outside.mp3': 9, '/assets/music/shop.mp3': 8, '/assets/ambience/rain.mp3': 3, '/assets/ambience/gust.mp3': 2, '/assets/ambience/door_bell.mp3': 1 }, { files: [] }),
  prefs: () => resolve({}, false),
  later: fades.later,
});
stack.push(at({ place: 'outside', weather: null }));
assert.equal(contexts.length, 0, 'no audio before a gesture: no autoplay');
fire('pointerdown');
await settle();
const ctx = contexts[0]!;
const outside = ctx.sources.find((s) => s.buffer?.duration === 9)!;
assert.ok(outside !== undefined && outside.startedAt !== null, 'the first tap starts the causeway loop, sound being on by default');

ctx.currentTime = 120;
stack.replace(at({ place: 'shop', weather: 'rain' })); // the title opening the counter
await settle();
const outsideGain = ctx.gains.find((g) => g.gain.last !== null && g.gain.last[0] === 0 && g.gain.last[1] === 120.4);
assert.ok(outsideGain !== undefined, 'the causeway fades out in 0.4 s, not the 1.5 s crossfade');
assert.ok(ctx.sources.some((s) => s.buffer?.duration === 8 && s.startedAt !== null), "the shop's own music starts");
fades.run();
assert.equal(outside.stopped, true, 'and the causeway loop is stopped, so nothing of it plays under the counter');

for (const fn of listeners.get('gotobeds:cue') ?? []) (fn as (e: unknown) => void)({ detail: 'door' });
await settle();
assert.ok(ctx.sources.some((s) => s.buffer?.duration === 1 && s.startedAt !== null), "a visitor's exit line plays the door's bell");
assert.ok(!ctx.sources.some((s) => s.buffer?.duration === 2 && s.startedAt !== null), 'and not the back room door\'s gust');
for (const fn of listeners.get('gotobeds:cue') ?? []) (fn as (e: unknown) => void)({ detail: 'back_door' });
await settle();
assert.ok(ctx.sources.some((s) => s.buffer?.duration === 2 && s.startedAt !== null), "a back-step exit's back_door cue plays the gust");
