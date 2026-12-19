// Which choices the beat at the counter offers, and when a trade offers no take; from real API output.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, dayText } from '../../src/counter/facts';
import { choiceSpecs, drawChoices, drawWork, goOnSpec, lookOffer, nightShortText } from '../../src/counter/talk/choices';
import { shelfBar } from '../../src/counter/scene';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';
import customerHere from './fixtures/customer/at_counter.json';
import customerNoHours from './fixtures/customer/no_hours.json';
import { talkFor } from '../../src/counter/talk/talk';
import { wantUnder } from '../../src/counter/talk/ledger';
import backMade from './fixtures/owing/made.json';
import backShelf from './fixtures/owing/shelf.json';
import backUnmade from './fixtures/owing/unmade.json';
import saltJar from '../make/fixtures/salt_jar.json';
import afterWilf from './fixtures/settled/after_wilf.json';
import eelAfternoon from '../make/fixtures/eel_afternoon.json';
import slotDone from './fixtures/settled/slot_done.json';
import bryonyState from './fixtures/bryony_state.json';
import emptyCounter from './fixtures/empty_counter.json';
import nightEmpty from './fixtures/night_empty_counter.json';
import josiah from './fixtures/josiah_day_two.json';
import walkScene from './fixtures/walk_scene.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';
import keepGranAsk from '../ask/fixtures/keep_gran_ask.json';

const labels = (specs: { label: string }[]): string[] => specs.map((s) => s.label);

const bryony = counterFrom(bryonyState as StateView);
const diagnosis = choiceSpecs(bryony.visit!);
assert.equal(bryony.visit?.guided, true);
assert.deepEqual(labels(diagnosis), [], 'the guided First offers only its case: no keeping it for later, no turning it down');
assert.deepEqual(lookOffer(bryony.visit!, () => undefined)?.lit, true, 'its case is the lit control');

// A diagnosis that is not the guided First: its case first, then keeping it for later, then turning it down; the two
// ways of letting go are quiet, and say plainly how they differ. The fields are turned on the captured visit.
const normal = { ...bryony.visit!, guided: false, declinable: true, deferrable: true };
const normalSpecs = choiceSpecs(normal);
assert.deepEqual(labels(normalSpecs), ['Keep it for later', 'Turn it down']);
assert.deepEqual(normalSpecs.map((s) => s.quiet), [true, true]);
assert.deepEqual(normalSpecs[0]?.command, { kind: 'next', payload: {} });
assert.deepEqual(normalSpecs[1]?.command, { kind: 'decline', payload: { visit: 'bryony_gran_tired' } });
const look = lookOffer(normal, () => undefined);
assert.equal(look?.label, 'Look into it');
assert.equal(look?.lit, undefined, 'only the guided First lights it');
assert.deepEqual(labels(choiceSpecs({ ...normal, declinable: false })), ['Keep it for later'], 'an offer the API says cannot be declined offers no decline');
assert.equal(lookOffer({ ...normal, kind: 'trade' }, () => undefined), null, 'only a diagnosis has a case to open');
// An ordinary customer: nothing keeps their case, so the API says it is not deferrable, and the quiet choice after the
// case lets them go by name.
const customer = choiceSpecs({ ...normal, declinable: false, deferrable: false });
assert.deepEqual(labels(customer), ['Let Bryony go']);
assert.deepEqual(customer.map((s) => [s.quiet, s.command]), [[true, { kind: 'next', payload: {} }]]);

const wilfState = (wilfAfterNext as CommandResult).state;
const wilf = counterFrom(wilfState);
const trade = choiceSpecs(wilf.visit!);
assert.equal(wilf.visit?.trade?.takeable, true);
assert.deepEqual(labels(trade), ['Take the trade', 'Let Wilf go'], 'letting a trade go names the visitor');
assert.deepEqual(trade[0], { action: 'take_trade', fill: {}, label: 'Take the trade', command: { kind: 'trade', payload: { visit: 'wilf_eels' } } });
assert.deepEqual(trade[1]?.command, { kind: 'next', payload: {} }, 'letting a trade go is next');
assert.equal(wilf.visit?.trade?.hours, 1);

// A trade the API says the shop cannot take now (no hours, or nothing to pay with) offers only letting it go: the take is
// not drawn at all, whatever the slot's hours say. The captured trade with its one field turned.
const untakeable = { ...wilf.visit!, trade: { ...wilf.visit!.trade!, takeable: false } };
assert.deepEqual(choiceSpecs(untakeable).map((s) => s.command), [{ kind: 'next', payload: {} }]);
assert.deepEqual(labels(choiceSpecs(untakeable)), ['Let Wilf go']);
const tight = counterFrom({ ...wilfState, hours_left: 0 });
assert.deepEqual(labels(choiceSpecs(tight.visit!)), ['Take the trade', 'Let Wilf go'], 'the page trusts takeable, not its own reading of the hours');

const day2 = counterFrom((josiah as CommandResult).state);
assert.equal(day2.visit?.who[0]?.id, 'josiah');
// Josiah's cart settles as he goes: no take, no letting go, only the slip's Go on, which sends next.
assert.equal(day2.visit?.trade?.settles, true);
assert.deepEqual(choiceSpecs(day2.visit!), []);
assert.deepEqual(goOnSpec(day2.visit)?.command, { kind: 'next', payload: {} });
assert.equal(goOnSpec(wilf.visit!), null, 'a trade the player weighs keeps its choices');

const scene = counterFrom(walkScene as StateView);
assert.deepEqual(labels(choiceSpecs(scene.visit!)), [], 'a scene with no decision offers none: it ends on the slip\'s Go on');
assert.deepEqual(goOnSpec(scene.visit)?.command, { kind: 'next', payload: {} });
assert.equal(goOnSpec(bryony.visit!), null, 'a beat with a decision has no Go on');

// A stop with something still to ask for (`ask_open`) holds a decision: the row offers letting the visitor go, the same
// `let_go` and `next` as any other, and no Go on stands beside it. Once asked, or with nothing to pay for it, Go on comes back.
const stopping = { ...scene.visit!, who: [{ id: 'bryony', name: 'Bryony Teale', called: 'Bryony', portrait: null }] };
const askOpen = { ...stopping, ask_open: true };
assert.deepEqual(labels(choiceSpecs(askOpen)), ['Let Bryony go']);
assert.deepEqual(choiceSpecs(askOpen)[0]?.command, { kind: 'next', payload: {} });
assert.equal(goOnSpec(askOpen), null, 'a stop with an ask open has no Go on');
assert.deepEqual(labels(choiceSpecs({ ...stopping, ask_open: false })), []);
assert.deepEqual(goOnSpec({ ...stopping, ask_open: false })?.command, { kind: 'next', payload: {} });

// Bryony calling back for the tea set aside for her: no decision and no button, only Go on, which sees her take it. The
// same villager waiting on day four with the tea on the shelf and nothing set aside is let go without it (the wall note
// sets one aside), and with none made the counter says so. Real captured states.
const made = counterFrom(backMade as StateView);
assert.equal(made.visit?.beat, 'bryony_back_for_tea');
assert.equal(made.visit?.owing?.set_aside, true);
assert.deepEqual(labels(choiceSpecs(made.visit!)), [], "the guided First's hand-over is her call-back: nothing to press");
assert.deepEqual(goOnSpec(made.visit)?.command, { kind: 'next', payload: {} });
const shelf = counterFrom(backShelf as StateView);
assert.deepEqual([shelf.visit?.beat, shelf.visit?.owing?.asidable], ['bryony_still_waiting', true]);
assert.deepEqual(labels(choiceSpecs(shelf.visit!)), ['Let Bryony go without it']);
assert.equal(choiceSpecs(shelf.visit!)[0]?.quiet, true);
assert.equal(goOnSpec(shelf.visit), null, 'a scene that waits on a decision has no Go on');
// Wilf's empty salt jar is a scene like any other: no decision, a plain Go on, and no wait while he is there. The wait
// for the cart comes once he has gone, on the settled counter.
const jar = counterFrom((saltJar as CommandResult).state);
assert.equal(jar.visit?.kind, 'scene');
assert.deepEqual(labels(choiceSpecs(jar.visit!)), []);
assert.notEqual(goOnSpec(jar.visit!), null);
assert.equal(jar.offeredWait, null, 'a visit never offers a wait');
const gone = afterWilf as CommandResult;
assert.deepEqual(gone.said.map((l) => l.id), ['wilf_leaves_pail']);
const settled = counterFrom(gone.state);
assert.equal(settled.visit, null);
assert.deepEqual([settled.offeredWait?.id, settled.offeredWait?.preview.arrives.weekday], ['carter', 'tuesday']);
// The empty jar puts a want on the wall, in the shop's voice, with the arrival it waits on.
assert.deepEqual(settled.wants.map((w) => [w.scene, w.line.spans.map((s) => s.text).join(''), wantUnder(w, settled.day.number)]),
  [['salt_jar_empty', 'You need salt for the eels.', 'The carter comes on Tuesday.']]);
assert.deepEqual(jar.wants, [], 'it goes up once the scene is seen');
assert.equal(wantUnder(settled.wants[0]!, settled.wants[0]!.arrives!.day), 'The carter comes today.', 'on the day it comes');
// Once the salt is in, the note says so and never names the carter again; the line under it is the API's.
const salted = counterFrom(eelAfternoon as StateView).wants[0]!;
assert.deepEqual([salted.line.spans[0]!.text, wantUnder(salted, 2)], ['The salt has come.', 'You can salt the eels now.']);
assert.equal(salted.decline, 'Leave them unsalted', 'the note turns the want down by what it gives up');
assert.equal(wantUnder({ ...salted, under: null }, 2), null, 'come, with no line under it from the API: nothing drawn');
const eventless = { ...settled.wants[0]!, event: null, event_name: null, arrives: null };
assert.equal(wantUnder(eventless, 2), null, 'a want that waits on no event names no arrival while its inputs are short');
assert.equal(wantUnder({ ...settled.wants[0]!, arrives: null }, 2), 'The carter has no day set.', 'a want with an event and no day says so');
const unmade = counterFrom(backUnmade as StateView);
assert.deepEqual(labels(choiceSpecs(unmade.visit!)), ['Say the sleep tea is not ready']);
assert.equal(goOnSpec(unmade.visit), null);
// The same day-four visit on the day the promise falls due (`last_chance`, set on the captured state; the server test pins the
// field): no later visit could be for it, so the row says she goes without it, as it does for one asidable.
const due = { ...unmade.visit!, owing: { ...unmade.visit!.owing!, last_chance: true } };
assert.deepEqual(labels(choiceSpecs(due)), ['Let Bryony go without it']);
assert.equal(choiceSpecs(due)[0]?.quiet, true);

// The ledger note's day: weekday, date and month, no year and no countdown.
assert.equal(wilf.ledger.length, 1);
assert.equal(wilf.ledger[0]?.villager.name, 'Bryony Teale');
assert.equal(dayText(wilf.ledger[0]!.due), 'Saturday 14 February');
assert.equal(counterFrom((emptyCounter as CommandResult).state).visit, null);
assert.equal(counterFrom((emptyCounter as CommandResult).state).ledger.length, 1, 'the commission stays on the wall with the counter empty');

// A done slot: nobody at the counter, nothing owed that can be done. The slip closes on the vignette the API names, after
// any reply, and nothing else is on offer.
const done = counterFrom((slotDone as CommandResult).state);
assert.equal(done.visit, null);
assert.equal(done.slotDone, true);
assert.equal(done.closing?.speaker.kind, 'shop');
const replies = (slotDone as CommandResult).said.map((line) => ({ line, people: [] }));
assert.deepEqual(talkFor(null, replies, done.closing).items.map((i) => i.line.id), [...replies.map((r) => r.line.id), done.closing!.id]);
assert.deepEqual(talkFor(bryony.visit, [], done.closing).items.length, bryony.visit!.lines.length, 'a visitor\'s lines never close on it');
assert.equal(counterFrom((emptyCounter as CommandResult).state).slotDone, false, 'an open case on the wall keeps the slot');
assert.equal(bryony.slotDone, false);
assert.equal(counterFrom(nightEmpty as StateView).closing, null, 'a night closes on no vignette');

// An ordinary customer: the card says what serving takes before the case is opened ("1 h"), and with the hours gone the
// serve stands down, greyed and saying why, while letting them go stays live. From real API output.
const here = counterFrom(customerHere as StateView);
const short = counterFrom(customerNoHours as StateView);
assert.deepEqual([here.visit?.serve_hours, here.visit?.serve_refused], [1, null]);
assert.deepEqual([short.visit?.serve_hours, short.visit?.serve_refused], [1, 'not_enough_hours']);
const figures = (node: HTMLElement): string[] => asFake(node).all().filter((e: FakeElement) => e.attrs['role'] === 'img').map((e) => e.attrs['aria-label'] ?? '');
assert.deepEqual(figures(drawWork(asDoc(new FakeDocument()), here.visit, true, here.slot)), ['Takes 1 hour']);
assert.deepEqual(figures(drawWork(asDoc(new FakeDocument()), short.visit, true, short.slot)), ['Takes 1 hour', '0 hours left']);
const actions = (node: HTMLElement): FakeElement[] => asFake(node).all().filter((e: FakeElement) => e.dataset['action'] !== undefined);
const live = actions(drawChoices(asDoc(new FakeDocument()), here.visit, true, null, () => undefined, here.slot.id));
assert.deepEqual(live.map((b) => [b.dataset['action'], b.dataset['stoodDown']]), [['look_into_it', undefined], ['let_go', undefined]]);
const doc = new FakeDocument();
const down = actions(drawChoices(asDoc(doc), short.visit, true, null, () => undefined, short.slot.id));
assert.deepEqual(down.map((b) => [b.dataset['action'], b.dataset['stoodDown'], b.attrs['aria-disabled']]),
  [['look_into_it', '', 'true'], ['let_go', undefined, undefined]], 'the serve stands down; letting them go stays');
assert.equal(down[0]?.attrs['aria-label'], 'Look into it: takes 1 hour, more than are left');
// A slot the calendar shut says so in the slot's phrase, whichever slot it is.
const shutLook = (slot: string): string | undefined =>
  actions(drawChoices(asDoc(new FakeDocument()), { ...short.visit!, serve_refused: 'slot_closed' }, true, null, () => undefined, slot))[0]?.attrs['aria-label'];
assert.deepEqual(['morning', 'afternoon', 'night'].map(shutLook),
  ['this morning', 'this afternoon', 'tonight'].map((p) => `Look into it: takes 1 hour, the shop is shut ${p}`));

// The bar that holds the room's controls is named for what is on it, not as a shelf beside the Shelves button.
assert.equal(asFake(shelfBar(asDoc(new FakeDocument()))).attrs['aria-label'], 'Around the shop');

// The card says whose serve it costs, from the visit's `who` (never its lines), in its text and its accessible name; with
// the hours gone the hours left follow on their own row.
const card = asFake(drawWork(asDoc(new FakeDocument()), here.visit, true, here.slot));
const who = here.visit?.who[0]?.called ?? '';
assert.deepEqual([who === '' ? null : card.querySelector<FakeElement>('.whose')?.text, card.attrs['role'], card.attrs['aria-label']],
  [`Serving ${who}`, 'group', `Serving ${who}`]);
assert.equal(card.querySelector<FakeElement>('.cost-row')?.text, `Serving ${who} · Takes 1 h`, 'one row: whose, then what it takes');
const renamed = asFake(drawWork(asDoc(new FakeDocument()), { ...here.visit!, who: [{ ...here.visit!.who[0]!, name: 'Agnes Cole', called: 'Agnes' }] }, true, here.slot));
assert.equal(renamed.attrs['aria-label'], 'Serving Agnes', 'the name follows the field');

// An ask whose night work tonight can't fit: its night picks are left out and the shop says why, with the hours the view
// carries (as the seal's line does).
const askHere = (keepGranAsk as StateView).counter;
assert.ok(askHere !== null && askHere.kind === 'ask');
const askSlot = counterFrom(keepGranAsk as StateView).slot.id;
const tooShort = { ...askHere, picks: [], night_short: { need: 6, left: 2 } };
assert.equal(nightShortText(tooShort.night_short), 'This working needs 6 hours. Only 2 are left before it falls due.');
const said = asFake(drawChoices(asDoc(new FakeDocument()), tooShort, true, null, () => undefined, askSlot)).all()
  .filter((e: FakeElement) => e.classList.contains('shop-line')).map((e) => e.text);
assert.deepEqual(said, ['This working needs 6 hours. Only 2 are left before it falls due.']);
assert.deepEqual(choiceSpecs(tooShort).map((s) => s.command.kind), ['next', 'decline'], 'it can still be let go or turned down');
