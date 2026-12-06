// The playthrough trace: silent until started and when a send fails, and every report it makes carries only the
// contract's fields, each an id, a count or a duration.
import assert from 'node:assert/strict';
import spec from '../../generated/openapi.json';
import {
  startTelemetry, traceClosed, traceLine, traceOpened, traceRefused, traceSave, traceStep, Tracer, type Spot,
} from '../../src/telemetry';

const control = (key: string | undefined, className = 'obj'): HTMLElement =>
  ({ dataset: key === undefined ? {} : { key }, className }) as unknown as HTMLElement; // a control's two read fields -- node has no DOM

function tracer(spots: Spot[] = []): { t: Tracer; sent: Record<string, unknown>[]; beacons: boolean[]; clock: { ms: number } } {
  const sent: Record<string, unknown>[] = [];
  const beacons: boolean[] = [];
  const clock = { ms: 0 };
  const t = new Tracer((body, beacon) => { sent.push(JSON.parse(body) as Record<string, unknown>); beacons.push(beacon); }, () => spots, () => clock.ms);
  return { t, sent, beacons, clock };
}

// Unstarted: every call is a no-op, and nothing reaches the network.
{
  const real = globalThis.fetch;
  let fetched = 0;
  globalThis.fetch = (() => { fetched += 1; return Promise.reject(new Error('no')); }) as typeof fetch;
  traceSave(3);
  traceOpened({ screen: 'grimoire' });
  traceOpened({ screen: 'threading', case: 'kit_ring' });
  traceClosed({ screen: 'threading', case: 'kit_ring' });
  traceStep(control('charm-a'), false);
  traceRefused(control('commit'));
  traceLine('l1');
  traceLine(null);
  assert.equal(fetched, 0, 'an unstarted trace sends nothing');
  globalThis.fetch = real;
}

// A send that throws is dropped, never raised.
{
  const t = new Tracer(() => { throw new Error('offline'); }, () => [], () => 0);
  t.setSave(1);
  assert.doesNotThrow(() => { t.opened({ screen: 'counter' }); t.error('boom', 'main.js:1'); t.leave(); });
}

// The save and the seconds since its previous report ride on every report; the first of a save has no `since`.
{
  const { t, sent, clock } = tracer();
  t.opened({ screen: 'front' });
  t.setSave(9);
  clock.ms = 1000;
  t.opened({ screen: 'counter' });
  clock.ms = 3500;
  t.opened({ screen: 'grimoire' });
  t.setSave(4);
  t.opened({ screen: 'counter' });
  assert.deepEqual(sent, [
    { kind: 'panel_open', panel: 'front' },
    { kind: 'panel_open', panel: 'counter', save: 9 },
    { kind: 'panel_open', panel: 'grimoire', save: 9, since: 2.5 },
    { kind: 'panel_open', panel: 'counter', save: 4 },
  ]);
}

// A minigame reports opening and closing with how long it was open; its steps, rules and refusals by key.
{
  const spots: Spot[] = [{ screen: 'counter' }, { screen: 'threading', case: 'kit_ring' }];
  const { t, sent, clock } = tracer(spots);
  t.opened({ screen: 'threading', case: 'kit_ring' });
  t.step(control('charm-yarrow'), false);
  t.step(control('clear'), true);
  t.step(control(undefined), false); // a control with no key names no piece: nothing is sent
  t.rulesOpened();
  t.refused(control(undefined, 'obj  choice'));
  t.refused(control('place-3'));
  clock.ms = 61_000;
  t.closed({ screen: 'threading', case: 'kit_ring' });
  t.closed({ screen: 'threading', case: 'kit_ring' }); // closed twice: reported once
  assert.deepEqual(sent.map(({ since: _, ...rest }) => rest), [
    { kind: 'minigame_open', minigame: 'threading', case: 'kit_ring' },
    { kind: 'step_add', piece: 'charm-yarrow' },
    { kind: 'step_undo', piece: 'clear' },
    { kind: 'rules_open', minigame: 'threading' },
    { kind: 'refused', target: 'obj.choice' },
    { kind: 'refused', target: 'place-3' },
    { kind: 'minigame_close', minigame: 'threading', case: 'kit_ring', seconds: 61 },
  ]);
}

// A line reports how long it stayed once another replaces it; the same line drawn again is not a new one.
{
  const { t, sent, clock } = tracer();
  t.lineShown('bryony_1');
  clock.ms = 4200;
  t.lineShown('bryony_1');
  clock.ms = 6300;
  t.lineShown('bryony_2');
  clock.ms = 7000;
  t.lineShown(null);
  assert.deepEqual(sent, [{ kind: 'dwell', line: 'bryony_1', seconds: 6.3 }, { kind: 'dwell', line: 'bryony_2', seconds: 0.7 }]);
}

// One leave per hiding, as a beacon, naming the top screen and the open minigame; the page shown again re-arms it.
{
  const spots: Spot[] = [{ screen: 'back_room' }, { screen: 'bottle', case: 'call_1' }, { screen: 'grimoire' }];
  const { t, sent, beacons } = tracer(spots);
  t.leave();
  t.leave();
  t.shown();
  t.leave();
  assert.deepEqual(sent, [
    { kind: 'leave', screen: 'grimoire', minigame: 'bottle', case: 'call_1' },
    { kind: 'leave', screen: 'grimoire', minigame: 'bottle', case: 'call_1' },
  ]);
  assert.deepEqual(beacons, [true, true]);
}

// The per-load cap: a loop that reports stops being sent.
{
  const { t, sent } = tracer();
  for (let i = 0; i < 5000; i++) t.step(control(`k${i}`), false);
  assert.equal(sent.length, 3000);
}

// No report carries a field the contract does not name, and every value fits an id, a number
// or a save: text has nowhere to go.
{
  type Spec = { components: { schemas: Record<string, { properties: Record<string, unknown> }> } };
  const schemas = (spec as unknown as Spec).components.schemas; // the parts of the contract read here -- JSON imports untyped
  const byKind = new Map<string, Set<string>>();
  for (const [name, schema] of Object.entries(schemas)) {
    if (!name.endsWith('Event')) continue;
    const kind = (schema.properties['kind'] as { const?: string; enum?: string[] }).const
      ?? (schema.properties['kind'] as { enum: string[] }).enum[0]!;
    byKind.set(kind, new Set(Object.keys(schema.properties)));
  }
  assert.equal(byKind.size, 11, 'the contract names every kind');
  const { t, sent, clock } = tracer([{ screen: 'diagnosis', case: 'gran_tired' }]);
  t.setSave(2);
  t.opened({ screen: 'diagnosis', case: 'gran_tired' });
  t.opened({ screen: 'Ebba wrote this' }); // a screen that is not an id is never sent
  t.opened({ screen: 'grimoire.notes' });
  t.step(control('mark:fever:yes'), false);
  t.step(control('undo'), true);
  t.refused(control('commit'));
  t.rulesOpened();
  t.lineShown('l1');
  clock.ms = 900;
  t.lineShown('l2');
  t.error('TypeError', 'https://site/assets/main-ab12.js?v=1:40');
  t.leave();
  t.stalled(1500);
  t.closed({ screen: 'diagnosis', case: 'gran_tired' });
  assert.equal(new Set(sent.map((r) => r['kind'])).size, 11, 'every kind was made');
  for (const report of sent) {
    const allowed = byKind.get(String(report['kind']));
    assert.ok(allowed !== undefined, `a kind the contract names: ${String(report['kind'])}`);
    for (const [key, value] of Object.entries(report)) {
      assert.ok(allowed.has(key), `${String(report['kind'])} carries only contract fields, not ${key}`);
      if (typeof value === 'string') assert.match(value, /^[A-Za-z0-9_.:/-]{0,64}$/, `${key} is an id`);
    }
  }
}

// A stall over a second reports its duration and the top screen; one at or under does not; the cap stops a page that blocks often.
{
  const { t, sent } = tracer([{ screen: 'counter' }, { screen: 'grimoire' }]);
  t.stalled(1000);
  t.stalled(120);
  t.stalled(1400);
  assert.deepEqual(sent, [{ kind: 'long_task', screen: 'grimoire', seconds: 1.4 }]);
  for (let i = 0; i < 50; i++) t.stalled(2000);
  assert.equal(sent.length, 20, 'one report plus nineteen more, the per-load cap of twenty');
}

// Started where the browser has no PerformanceObserver or no longtask type: nothing is observed and nothing throws; where it
// has one, an entry's duration reaches the tracer.
{
  const base = { addEventListener: () => undefined, document: { visibilityState: 'visible', addEventListener: () => undefined },
    performance: { now: () => 0 }, navigator: {}, fetch: () => Promise.resolve(new Response()) };
  assert.doesNotThrow(() => startTelemetry(base as unknown as Window, () => [])); // a stand-in window -- node has no DOM
  const observed: unknown[] = [];
  class Refusing { constructor(_cb: unknown) { /* stand-in */ } observe(opts: unknown): void { observed.push(opts); throw new TypeError('unsupported'); } }
  assert.doesNotThrow(() => startTelemetry({ ...base, PerformanceObserver: Refusing } as unknown as Window, () => [])); // a stand-in window -- node has no DOM
  assert.deepEqual(observed, [{ type: 'longtask' }]);
  const bodies: string[] = [];
  let callback: ((list: { getEntries: () => { duration: number }[] }) => void) | undefined;
  class Watching { constructor(cb: typeof callback) { callback = cb; } observe(): void { /* stand-in */ } }
  const win = { ...base, PerformanceObserver: Watching, fetch: (_u: string, init: { body: string }) => { bodies.push(init.body); return Promise.resolve(new Response()); } };
  startTelemetry(win as unknown as Window, () => [{ screen: 'counter' }]); // a stand-in window -- node has no DOM
  callback?.({ getEntries: () => [{ duration: 600 }, { duration: 2300 }] });
  assert.deepEqual(bodies.map((b) => JSON.parse(b) as unknown), [{ kind: 'long_task', screen: 'counter', seconds: 2.3 }]);
}

// An error reports its class name or a fixed word, never a message; a name that is not an identifier is not sent.
{
  const { t, sent } = tracer();
  t.error('TypeError', 'main.js:1');
  t.error('Bryony wept at the counter', 'main.js:2');
  assert.deepEqual(sent.map((r) => r['name']), ['TypeError', 'Error']);
  assert.ok(sent.every((r) => !('message' in r)));
}

// Started on a page whose sends fail: the error and leave handlers still never throw.
{
  const listeners: Record<string, ((ev: unknown) => void)[]> = {};
  const on = (type: string, fn: (ev: unknown) => void): void => { (listeners[type] ??= []).push(fn); };
  const doc = { visibilityState: 'hidden', addEventListener: on };
  const win = {
    addEventListener: on, document: doc, performance: { now: () => 0 },
    navigator: { sendBeacon: () => { throw new Error('blocked'); } },
    fetch: () => Promise.reject(new Error('offline')),
  } as unknown as Window; // a stand-in window -- node has no DOM
  startTelemetry(win, () => [{ screen: 'counter' }]);
  assert.doesNotThrow(() => {
    for (const fn of listeners['error'] ?? []) fn({ error: new TypeError('boom'), message: 'boom', filename: 'https://x/main.js', lineno: 3 });
    for (const fn of listeners['unhandledrejection'] ?? []) fn({ reason: 'not an error' });
    for (const fn of listeners['visibilitychange'] ?? []) fn({});
    traceOpened({ screen: 'grimoire' });
  });
}
