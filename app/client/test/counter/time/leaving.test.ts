// A visitor left standing as the slot moves on is seen out where they stood: the lines marked `in_ended_slot` are read in
// the room the command was sent from, and the last one's "Go on" brings the night and the slot play lands in
// (docs/decisions/counter.md, "Every visit ends with the visitor going"). Driven through the counter's own page state
// over captured answers, with a server that keeps the place as the real one does.
import assert from 'node:assert/strict';
import type { CommandResult, PlaceView, StateView } from '../../../src/api';
import { CounterState } from '../../../src/counter/state';
import { chooseSave } from '../../../src/counter/load';
import { StateStack } from '../../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, settle, stubObserver } from '../../dom';
import ivyHere from '../fixtures/leaving/ivy_here.json';
import ivyLeft from '../fixtures/leaving/ivy_left.json';
import hobHere from '../fixtures/leaving/hob_here.json';
import hobLeft from '../fixtures/leaving/hob_left.json';
import waitHere from '../fixtures/leaving/wait_here.json';
import waitLeft from '../fixtures/leaving/wait_left.json';
import emptyHere from '../fixtures/empty_counter.json';
import overState from '../../endcard/fixtures/nine_nights_over.json';

stubObserver();
(globalThis as { MutationObserver?: unknown }).MutationObserver = class { observe(): void {} };

const SAVE = 1;
const start = (after: number): PlaceView => ({ after, said: [], passed: [], index: 0, pages: false, note: null, screens: [] });
const copy = <T>(value: T): T => structuredClone(value);

/** The server: one save at `state`, the place it keeps, and `left`, the answer to the next command it plays. */
class Server {
  readonly commands: string[] = [];
  placeStatus = 204;
  constructor(public state: StateView, public left: CommandResult | null, public place: PlaceView = start(state.commands)) {
    globalThis.fetch = (async (url: string, init?: RequestInit) => this.answer(url, init)) as unknown as typeof fetch; // answers only what the page reads -- not a whole Response
  }
  play(): CommandResult {
    const left = this.left as CommandResult;
    [this.state, this.place, this.left] = [left.state, left.place, null];
    return left;
  }
  private answer(url: string, init?: RequestInit) {
    const reply = (status: number, body: unknown = {}) => ({ ok: status < 300, status, json: async () => copy(body) });
    const sent = init?.body === undefined ? null : JSON.parse(String(init.body));
    if (url.endsWith('/state')) return reply(200, this.state);
    if (url.endsWith('/end-slot-preview')) return reply(200, { lets_go: false });
    if (url.endsWith('/commands')) {
      this.commands.push(sent.kind);
      return this.left === null ? reply(409) : reply(200, this.play());
    }
    assert.ok(url.endsWith('/place'), url);
    if (sent === null) return reply(200, { ...this.place, walk: null });
    if (this.placeStatus === 204 && sent.after === this.place.after) this.place = { ...this.place, index: sent.index };
    return reply(this.placeStatus);
  }
}

/** The page over `server`, as a reload opens it. */
async function open(server: Server) {
  const doc = new FakeDocument();
  const root = new FakeElement('main', doc);
  (globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
  const rung: string[] = [];
  doc.addEventListener('gotobeds:cue', (e) => rung.push((e as { detail?: string }).detail ?? ''));
  const stack = new StateStack(asDom(root));
  chooseSave(SAVE);
  stack.push(new CounterState(stack, () => ({ covers: true, enter() {}, exit() {} })));
  await settle();
  const button = (action: string): FakeElement => {
    const found = root.all().find((e) => e.tag === 'button' && e.dataset['action'] === action);
    assert.ok(found !== undefined, `no ${action}`);
    return found;
  };
  return {
    doc, root, stack, rung, button, server,
    line: () => root.querySelector<FakeElement>('.slip')?.dataset['line'] ?? null,
    slot: () => root.querySelector<FakeElement>('.counter')?.dataset['slot'],
    strip: () => root.querySelector<FakeElement>('.weekstrip')?.text,
    face: () => root.querySelector<FakeElement>('.portrait')?.all().length ?? 0,
    veils: () => root.all().filter((e) => e.className === 'veil').length,
    tap: async (action: string) => { const b = button(action); b.focus(); b.click(); await settle(); await settle(); },
    /** A tap in the dark, which brings its end at once. */
    skip: async () => { doc.dispatchEvent(new Event('click', { cancelable: true })); await settle(); },
  };
}
type Page = Awaited<ReturnType<typeof open>>;

const here = (state: unknown, left: unknown): Server => new Server(copy(state) as StateView, copy(left) as CommandResult);

/** Buttons a tap can work. */
const live = (page: Page): string[] => page.root.all().filter((e) => e.tag === 'button' && e.attrs['inert'] === undefined && e.attrs['aria-disabled'] === undefined)
  .map((e) => e.dataset['action'] ?? e.text);

// Ivy, left on Friday afternoon: she goes in Friday's room, then the night falls and Tuesday's own line is read.
{
  const page = await open(here(ivyHere, ivyLeft));
  const friday = page.strip();
  await page.tap('end_slot');
  assert.equal(page.veils(), 0, 'no night before she has gone');
  assert.deepEqual([page.line(), page.slot(), page.strip()], ['ivy_bottle_goes_left', 'afternoon', friday]);
  assert.ok(page.face() > 0, 'her face is in the hatch as she goes');
  assert.deepEqual(page.rung, ['door'], 'the bell rings as she goes');
  assert.deepEqual(live(page).sort(), ['go_on', 'menu'], 'only the way on, and the way out');
  assert.ok(page.doc.focused === page.button('go_on'), 'the focus is on the way on');
  assert.ok(page.root.querySelector('.pips') === null, 'one line, so nothing is counted: the rest is another day');
  await page.tap('go_on');
  assert.equal(page.veils(), 1, 'then the night');
  assert.deepEqual([page.line(), page.strip()], ['ivy_bottle_goes_left', friday], 'her line stays as the dark falls');
  await page.skip();
  assert.deepEqual([page.line(), page.slot(), page.veils()], ['summer_quiet', 'morning', 0]);
  assert.notEqual(page.strip(), friday);
  const visit = (ivyLeft as CommandResult).state.counter!.lines;
  assert.equal(page.root.querySelector<FakeElement>('.pips')?.kids.length, 1 + visit.length, 'her line is not counted among Tuesday\'s');
  assert.deepEqual(page.rung, ['door'], 'and the bell is not rung again');
  assert.ok(page.doc.focused === page.button('go_on'), 'the focus goes on with the reading');
  assert.equal(page.server.place.index, 1, 'the server knows her line is read');
  await page.tap('go_on');
  assert.equal(page.line(), visit[0]?.id, 'and the next visit follows');
  await page.tap('end_slot');
  assert.deepEqual(page.server.commands, ['end_slot', 'end_slot'], 'commands are sent again');
}

// Hob, left in the afternoon with nobody after him that night: the new room has nothing said in it.
{
  const page = await open(here(hobHere, hobLeft));
  await page.tap('end_slot');
  assert.deepEqual([page.line(), page.slot()], ['hob_bottle_goes_left', 'afternoon']);
  await page.tap('go_on');
  await page.skip();
  assert.deepEqual([page.line(), page.slot()], [null, 'night']);
  assert.deepEqual(page.rung, ['door']);
}

// A wait sees the visitor out before it passes the days. Sent from the calendar's sheet, which closes for it: the focus
// still comes to the way on.
{
  const page = await open(here(waitHere, waitLeft));
  await page.tap('open_calendar');
  assert.equal(page.stack.depth, 2);
  const sheet = page.stack.top() as unknown as { send(kind: string, payload: object, control: unknown): void }; // the counter's own sender, as the sheet's "Wait" calls it -- the stack's top is typed as a bare state
  sheet.send('wait_for', { target: 'cobb' }, page.root);
  await settle();
  assert.deepEqual([page.stack.depth, page.line(), page.slot()], [1, 'ivy_customer_goes_left', 'morning']);
  assert.ok(page.doc.focused === page.button('go_on'));
  await page.tap('go_on');
  await page.skip();
  assert.equal(page.line(), 'days_passed');
}

// Nobody there, or nothing marked: the night falls at once, as it always has.
{
  const left = copy(ivyLeft) as CommandResult;
  left.place.said = left.place.said.filter((s) => !s.in_ended_slot);
  const page = await open(here((emptyHere as CommandResult).state, left));
  const before = [page.line(), page.slot()];
  await page.tap('end_slot');
  assert.equal(page.veils(), 1, 'no Go on first');
  assert.deepEqual([page.line(), page.slot()], before, 'nothing redrawn until the dark');
  await page.skip();
  assert.equal(page.line(), 'summer_quiet');
}

// On a phone a page long with slips scrolls the focused Go on to the screen's edge: the line it closes is brought into view.
{
  const seen: string[] = [];
  (FakeElement.prototype as unknown as { scrollIntoView: () => void }).scrollIntoView = function (this: FakeElement) { seen.push(this.className); }; // the fake has no scrolling -- node has no DOM
  const page = await open(here(ivyHere, ivyLeft));
  seen.length = 0;
  await page.tap('end_slot');
  assert.ok(seen.some((c) => c.includes('slip')), 'the slip is scrolled into view');
  delete (FakeElement.prototype as unknown as { scrollIntoView?: () => void }).scrollIntoView; // the fake does not scroll -- node has no DOM
}

// While the old room is up the server has already moved on: no control there sends anything, tapped however it is.
{
  const page = await open(here(ivyHere, ivyLeft));
  await page.tap('end_slot');
  for (const button of page.root.all().filter((e) => e.tag === 'button' && !['menu', 'go_on'].includes(e.dataset['action'] ?? ''))) {
    assert.equal(button.attrs['inert'], '', `${button.dataset['action'] ?? button.text} cannot be reached`);
  }
  assert.deepEqual(page.root.all().filter((e) => e.className.split(' ').includes('target') && e.attrs['inert'] !== undefined).map((e) => e.dataset['action']), [], 'nothing stood down glows');
  page.button('end_slot').click();
  await settle();
  assert.deepEqual([page.server.commands, page.stack.depth], [['end_slot'], 1]);
}

// A reload with the exit up reads it first in the new room; one after it has been read does not say it again.
{
  const server = here(ivyHere, ivyLeft);
  const page = await open(server);
  await page.tap('end_slot');
  const again = await open(server);
  assert.deepEqual([again.line(), again.slot(), again.veils()], ['ivy_bottle_goes_left', 'morning', 0]);
  assert.ok(live(again).includes('open_calendar'), 'the new room is live');
  await again.tap('go_on');
  assert.deepEqual([again.line(), again.slot()], ['summer_quiet', 'morning']);
}
{
  const server = here(ivyHere, ivyLeft);
  const page = await open(server);
  await page.tap('end_slot');
  await page.tap('go_on'); // in the dark
  const again = await open(server);
  assert.deepEqual([again.line(), again.slot()], ['summer_quiet', 'morning']);
}

// The move of the reading refused, or failed: the page goes on all the same, and sends commands again.
for (const status of [409, 500]) {
  const server = here(ivyHere, ivyLeft);
  const page = await open(server);
  await page.tap('end_slot');
  server.placeStatus = status;
  await page.tap('go_on');
  await page.skip();
  assert.deepEqual([page.line(), page.slot()], ['summer_quiet', 'morning']);
  await page.tap('end_slot');
  assert.equal(server.commands.length, 2);
}

// Ended on another device: this one's command comes back stale. One command behind with the exit unread, it is seen here
// in the room still drawn; read there already, or more than one command behind, the newest room is drawn as ever.
for (const [index, behind, line, slot] of [[0, 1, 'ivy_bottle_goes_left', 'afternoon'], [1, 1, 'summer_quiet', 'morning'], [0, 2, 'ivy_bottle_goes_left', 'morning']] as const) {
  const server = here(ivyHere, ivyLeft);
  const page = await open(server);
  server.play();
  server.state.commands += behind - 1;
  server.place = { ...server.place, after: server.state.commands, index };
  await page.tap('end_slot');
  if (page.veils() > 0) await page.skip();
  assert.deepEqual([page.line(), page.slot()], [line, slot], `index ${index}, ${behind} behind`);
}

// A name written on the list as the beat was let go, then an exit: both are read there, counted together, in order.
{
  const left = copy(ivyLeft) as CommandResult;
  const exit = left.place.said[0]!;
  left.place.said.unshift({ ...copy(exit), line: { ...copy(exit.line), id: 'list_written_2', speaker: { kind: 'shop', id: null, name: null }, spans: [{ text: 'A name.', points_at: [], cue: null }] } });
  const page = await open(here(ivyHere, left));
  await page.tap('end_slot');
  assert.deepEqual([page.line(), page.slot(), page.root.querySelector<FakeElement>('.pips')?.kids.length, page.rung], ['list_written_2', 'afternoon', 2, []]);
  await page.tap('go_on');
  assert.deepEqual([page.line(), page.slot(), page.veils(), page.rung], ['ivy_bottle_goes_left', 'afternoon', 0, ['door']]);
  assert.deepEqual(live(page).sort(), ['go_on', 'menu']);
  assert.ok(page.doc.focused === page.button('go_on'));
  await page.tap('go_on');
  await page.skip();
  assert.deepEqual([page.line(), page.slot()], ['summer_quiet', 'morning']);
}

// The command that ends play: the visitor goes in the room they stood in, then the end card comes up, once.
{
  const left = copy(ivyLeft) as CommandResult;
  left.state = { ...(copy(overState) as StateView), commands: left.state.commands };
  left.place.said = left.place.said.slice(0, 1);
  const page = await open(here(ivyHere, left));
  const cards = () => page.root.all().filter((e) => e.className.includes('end-card')).length;
  await page.tap('end_slot');
  assert.deepEqual([page.line(), cards()], ['ivy_bottle_goes_left', 0]);
  await page.tap('go_on');
  await page.skip();
  assert.deepEqual([cards(), page.line(), page.veils()], [1, null, 0]);
}

// Motion off: the same order with no dark between.
{
  const page = await open(here(ivyHere, ivyLeft));
  page.doc.documentElement.dataset['motion'] = 'off';
  await page.tap('end_slot');
  assert.deepEqual([page.line(), page.slot()], ['ivy_bottle_goes_left', 'afternoon']);
  await page.tap('go_on');
  assert.deepEqual([page.line(), page.slot(), page.veils()], ['summer_quiet', 'morning', 0]);
}

// The player leaves for the title while the night is falling: it lands nowhere, and closes nothing over the title.
{
  const page = await open(here(ivyHere, ivyLeft));
  await page.tap('end_slot');
  await page.tap('go_on');
  assert.equal(page.veils(), 1);
  const still = { covers: false, enter() {}, exit() {} };
  page.stack.replace({ ...still, covers: true });
  page.stack.push(still);
  await page.skip();
  assert.deepEqual([page.stack.depth, page.stack.top()], [2, still], 'the sheet on the title stays');
}
