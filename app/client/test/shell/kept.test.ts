// What a reload reopens (docs/decisions/account.md, "Leaving to the menu comes back to the same place"): the stack
// gathers what each open state keeps, bottom first, and tells the keeper on every push, pop and change; a working keeps
// its plan until it is committed and takes back only a plan that still fits its case; and the back room reopens only
// work it still offers.
import assert from 'node:assert/strict';
import type { LineView, PlaceView, Screen, StateView, ThreadingView } from '../../src/api';
import { reopenOver, tableOf } from '../../src/backroom/reopen';
import { backRoomFrom, type BackRoom } from '../../src/backroom/facts';
import { keptList } from '../../src/backroom/working';
import { StateStack, type PageState } from '../../src/shell/stack';
import { ThreadingState, type Job } from '../../src/threading/state';
import { FakeDocument, FakeElement, asDom, serve, settle, stubObserver, tap } from '../dom';
import kitJson from '../threading/fixtures/kit_keeping.json';
import nightJson from '../backroom/fixtures/night_at_wat.json';
import slackJson from '../backroom/fixtures/night_slack_kit.json';
import almsJson from '../backroom/fixtures/night_alms_release.json';

stubObserver();

function sheet(kept: Screen | null): PageState {
  return { covers: false, enter() {}, exit() {}, keep: () => kept };
}

// Bottom first, leaving out what keeps nothing; told on push, pop and `kept`.
{
  const stack = new StateStack(asDom(new FakeElement('main', new FakeDocument())));
  const told: Screen[][] = [];
  stack.push(sheet(null));
  stack.onKept((screens) => told.push(screens));
  stack.push(sheet({ screen: 'back_room', table: null }));
  stack.push(sheet({ screen: 'window' }));
  stack.kept();
  stack.pop();
  assert.deepEqual(told, [[{ screen: 'back_room', table: null }], [{ screen: 'back_room', table: null }, { screen: 'window' }],
    [{ screen: 'back_room', table: null }, { screen: 'window' }], [{ screen: 'back_room', table: null }]]);
  stack.onKept(null);
  stack.pop();
  assert.equal(told.length, 4, 'nothing is told once the keeper has gone');
}

// A pencilled list comes back only while every id is still the case's, within its length, once each when it must be.
assert.deepEqual(keptList(['a', 'b'], ['a', 'b', 'c'], 3, true), ['a', 'b']);
assert.deepEqual(keptList(['a', 'z'], ['a', 'b'], 3, true), [], 'an id the case no longer has drops the plan');
assert.deepEqual(keptList(['a', 'a'], ['a'], 3, true), [], 'a charm taken off twice');
assert.deepEqual(keptList(['a', 'a'], ['a'], 3, false), ['a', 'a'], 'a layer may repeat');
assert.deepEqual(keptList(['a', 'a', 'a', 'a'], ['a'], 3, false), [], 'more layers than the bottle holds');
assert.deepEqual(keptList(undefined, ['a'], 3, false), []);

// The threading keeps its cord until the commit, takes back a cord that fits, and starts empty from one that does not.
{
  const table = kitJson as ThreadingView;
  const job: Job = { tie: { kind: 'thread', visit: 'v_kit' }, threading: 'kit_keeping', title: 'Kit', who: 'Wat', due: 'Friday', price: [], sidePrice: null, first: true };
  const charm = table.charms[0]!.id;
  const fits = [charm, ...Array.from({ length: table.places - 1 }, () => null)];
  const open = (ring: (string | null)[], picked: string | null = null, walked = false, guide = table.guide.slice(0, 0)) => {
    const root = new FakeElement('main', new FakeDocument());
    const stack = new StateStack(asDom(root));
    const done: unknown[] = [];
    const state = new ThreadingState(stack, { saveId: 7, commands: 3, job, table: { ...table, guide } }, (o) => done.push(o), { ring, picked }, walked);
    stack.push(state);
    return { state, stack, done, layer: root.kids[0] as FakeElement };
  };
  assert.deepEqual(open(fits, charm).state.keep(), { screen: 'threading', visit: 'v_kit', ring: fits, picked: charm, walked: false });
  assert.deepEqual(open(fits, 'not_a_charm').state.keep(), { screen: 'threading', visit: 'v_kit', ring: fits, picked: null, walked: false });
  const empty = Array.from({ length: table.places }, () => null);
  assert.deepEqual(open([...fits, null]).state.keep(), { screen: 'threading', visit: 'v_kit', ring: empty, picked: null, walked: false }, 'too many places');
  assert.deepEqual(open(['not_a_charm', ...fits.slice(1)]).state.keep(), { screen: 'threading', visit: 'v_kit', ring: empty, picked: null, walked: false });
  assert.deepEqual(open([charm, charm, ...fits.slice(2)]).state.keep(), { screen: 'threading', visit: 'v_kit', ring: empty, picked: null, walked: false }, 'one charm twice');
  const full = ['tooth', 'bit', 'feather', 'grass'];
  const unguided = open(full);
  const server = serve({ status: 200, body: { state: {}, said: [], passed: [], meets: [], place: {} } });
  tap(unguided.layer, '[data-key="commit"]');
  await settle();
  server.restore();
  assert.equal(unguided.stack.depth, 0, 'a commit with no walk-through goes straight back to the room');
  // A walk-through a reload found open: locked as committed, kept as walked, and its Back hands the room nothing.
  const walked = open(full, null, true, table.guide);
  assert.deepEqual(walked.state.keep(), { screen: 'threading', visit: 'v_kit', ring: full, picked: null, walked: true });
  assert.ok(walked.state.walking);
  tap(walked.layer, '[data-key="leave"]');
  assert.deepEqual([walked.stack.depth, walked.done], [0, [null]]);
}

// The back room reopens a working only while it offers it and it can be worked; its table reads what the place holds.
{
  const opened: string[] = [];
  const hands = { window: () => opened.push('window'), jars: () => opened.push('jars'), end: () => opened.push('end'),
    calendar: (wait: string | null) => opened.push(`calendar ${wait}`), grimoire: () => opened.push('grimoire'), letGo: (ask: { visit: string }) => opened.push(`letGo ${ask.visit}`),
    release: (work: { visit: string }) => opened.push(`release ${work.visit}`), renew: (renew: { ring: string }) => opened.push(`renew ${renew.ring}`),
    work: (work: { visit: string }, plan: unknown) => opened.push(`work ${work.visit} ${JSON.stringify(plan)}`) };
  const night = backRoomFrom(nightJson as StateView);
  const owed = night.work[0]!;
  const room: BackRoom = { ...night, work: [{ ...owed, visit: 'a', workable: true }, { ...owed, visit: 'b', workable: false }] };
  reopenOver({ screen: 'threading', visit: 'a', ring: ['x'], picked: null, walked: false }, room, hands);
  reopenOver({ screen: 'threading', visit: 'b', ring: [], picked: null, walked: false }, room, hands);
  reopenOver({ screen: 'threading', visit: 'gone', ring: [], picked: null, walked: false }, room, hands);
  reopenOver({ screen: 'bottle', visit: 'a', plan: [], walked: false }, room, hands);
  reopenOver({ screen: 'calendar', wait: 'carter' }, room, hands);
  const ask = { visit: 'c', first: 'Wat', view: { promise_broken: true, ordinary_customer: false, ring: null, promise: null, no_second_chance: null } };
  const calling = night.callings[0]!;
  const lapsed: BackRoom = { ...room, callings: [{ ...calling, visit: 'c', letGo: ask }, { ...calling, visit: 'd', letGo: null }] };
  reopenOver({ screen: 'let_it_go', visit: 'c' }, lapsed, hands);
  reopenOver({ screen: 'let_it_go', visit: 'd' }, lapsed, hands);
  reopenOver({ screen: 'let_it_go', visit: 'gone' }, lapsed, hands);
  assert.deepEqual(opened, ['work a {"ring":{"ring":["x"],"picked":null}}', 'calendar carter', 'letGo c']);
  // A ring's sheet comes back for a renewal by its ring, for a one-tap releasing by its visit, and stays shut when the
  // room no longer offers the work or offers it greyed.
  opened.length = 0;
  const slack = backRoomFrom(slackJson as StateView);
  const renew = slack.rings.find((r) => r.ring === 'kit')?.renew;
  assert.ok(renew !== null && renew !== undefined);
  const withRenew = (workable: boolean): BackRoom => ({ ...slack, rings: slack.rings.map((r) => (r.ring === 'kit' ? { ...r, renew: { ...renew, workable } } : r)) });
  reopenOver({ screen: 'ring_sheet', ring: 'kit' }, withRenew(true), hands);
  reopenOver({ screen: 'ring_sheet', ring: 'kit' }, withRenew(false), hands);
  reopenOver({ screen: 'ring_sheet', ring: 'gone' }, withRenew(true), hands);
  reopenOver({ screen: 'ring_sheet', ring: 'kit' }, { ...slack, rings: [] }, hands);
  const alms = backRoomFrom(almsJson as StateView);
  const one = alms.releases[0]!;
  assert.ok(one.oneTap);
  const withRelease = (patch: object): BackRoom => ({ ...alms, releases: [{ ...one, visit: 'r', ...patch }] });
  reopenOver({ screen: 'ring_sheet', ring: one.ring, visit: 'r' }, withRelease({ workable: true }), hands);
  reopenOver({ screen: 'ring_sheet', ring: one.ring, visit: 'r' }, withRelease({ workable: false }), hands);
  reopenOver({ screen: 'ring_sheet', ring: one.ring, visit: 'r' }, withRelease({ workable: true, oneTap: false }), hands);
  reopenOver({ screen: 'ring_sheet', ring: one.ring, visit: 'gone' }, withRelease({ workable: true }), hands);
  assert.deepEqual(opened, ['renew kit', 'release r']);
  opened.length = 0;
  const line: LineView = { id: 'l', speaker: { kind: 'shop', id: null, name: null }, mood: 'neutral', spans: [], figures: [] };
  const place: PlaceView = { after: 1, said: [{ line, people: [], in_ended_slot: false }], passed: [], index: 0, pages: false, note: 'a note', screens: [] };
  assert.deepEqual(tableOf(place, 'said'), [line]);
  assert.deepEqual(tableOf(place, 'note').map((l) => l.spans[0]?.text), ['a note']);
  assert.deepEqual(tableOf(place, null), []);
}
