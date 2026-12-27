// A patron's terms for night work, from real API output: once Wat's renewal is promised he stays at the counter, the
// promise is not read twice, his terms are the choices with what each brings in, and taking one sends a `terms` command
// whose answer he says and the wall remembers.
import assert from 'node:assert/strict';
import type { CommandResult, LineView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { choiceSpecs, drawChoices, drawWork } from '../../src/counter/talk/choices';
import { drawLedger, noteOf } from '../../src/counter/talk/ledger';
import { talkFor } from '../../src/counter/talk/talk';
import { letGoLines } from '../../src/counter/time/letgo';
import askedJson from './fixtures/wat_terms_asked.json';
import takenJson from './fixtures/wat_terms_taken.json';
import wallJson from './fixtures/wat_terms_wall.json';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const asked = askedJson as CommandResult;
const taken = takenJson as CommandResult;
const visit = counterFrom(asked.state).visit!;

assert.equal(visit.beat, 'wat_kit_renewal', 'Wat stays at the counter while his terms are asked');
assert.equal(visit.picks, null);
const reply = (line: LineView) => ({ line, people: visit.who });
assert.deepEqual(talkFor(visit, asked.said.map(reply)).items.map((i) => i.line.id), ['wat_leaves_ring'],
  'the promise is read once, as the reply');
assert.deepEqual(talkFor(visit, []).items.map((i) => i.line.id), ['wat_leaves_ring'], 'and again after a reload');

assert.deepEqual(choiceSpecs(visit).map((s) => s.command), [
  { kind: 'terms', payload: { visit: 'wat_kit_renewal', term: 'wat_chestnuts' } },
  { kind: 'terms', payload: { visit: 'wat_kit_renewal', term: 'wat_spirits' } },
  { kind: 'terms', payload: { visit: 'wat_kit_renewal', term: 'wat_nothing' } },
], 'each term is a choice, and nothing else is offered');

const [chestnuts, spirits, nothing] = visit.terms!;
assert.deepEqual(chestnuts!.brings.map((h) => [h.name, h.held_now, h.held_after]), [['Horse chestnuts', 0, 2]],
  'a rarity says what it brings into stock');
assert.deepEqual([spirits!.kind, spirits!.page, nothing!.kind], ['secret', 'Spirits', 'nothing'], 'a secret names its page');

const wat = asked.state.ledger.find((e) => e.visit === 'wat_kit_renewal')!;
assert.deepEqual(noteOf(wat).terms, [], 'the wall does not offer what the counter offers');

assert.equal(taken.said[0]?.id, 'wat_pays_chestnuts', 'he answers what was asked');
assert.ok(taken.said.length === 2 && taken.said[1]!.id === 'wat_kit_renewal_goes_promised', 'then he goes in his own manner, the work left with you');
assert.notEqual(taken.state.counter?.beat, 'wat_kit_renewal', 'and goes');
assert.ok(taken.state.counter === null || taken.state.counter.serve_hours > 0 || taken.state.counter.beat === 'amos_honey_winter', 'only Amos\'s settling jar and the morning\'s ordinary customers come after him');
assert.equal(noteOf(taken.state.ledger.find((e) => e.visit === 'wat_kit_renewal')!).asked,
  'Owes you 2 Horse chestnuts');

const preview = { due_today: [], due_today_all: true, ahead: [{ beat: 'wat_kit_renewal', kind: 'diagnosis', effect: 'asks_nothing', who: visit.who, due: null, takes: [] }],
  wants: [], hours_unspent: 0, next_slot: 'afternoon', lapses: [], stays: [], stays_gone: [], gives_way: [], skipped: [], line: null, cart: null } as never;
assert.deepEqual(letGoLines(preview, counterFrom(asked.state).slot), ['Wat Fenner leaves, and you have asked nothing for the work.']);

// A price is one card wherever it is asked: with nobody at the counter, the wall note carries the card the counter top
// draws for the same terms, and the choices above it.
const wall = wallJson as StateView;
const asking = wall.ledger.find((e) => e.terms.length > 0)!;
assert.equal(wall.counter, null, 'nobody is at the counter');
const rows = (card: FakeElement | null): string[] => (card?.all() ?? []).filter((e) => e.classList.contains('pair')).map((e) => e.text);
const onWall = asFake(drawLedger(asDoc(new FakeDocument()), wall.ledger, () => {}));
const choices = asFake(drawChoices(asDoc(new FakeDocument()), { ...visit, terms: asking.terms }, true, null, () => {}, counterFrom(asked.state).slot.id));
const atCounter = choices.querySelector<FakeElement>('.terms-card');
assert.ok(atCounter !== null && choices.kids.at(-1) === atCounter, 'at the counter the card is the last thing in the choices, under every one');
const onTop = asFake(drawWork(asDoc(new FakeDocument()), { ...visit, terms: asking.terms }, true));
assert.ok(onTop.classList.contains('terms-card') && onTop.classList.contains('case-slot'), 'the counter top draws the same card, shown on a wide screen');
assert.deepEqual(rows(onTop), rows(atCounter), 'the counter top\'s card is the choices\' card, fed by the same fields');
assert.deepEqual(onTop.all().filter((e) => e.classList.contains('k')).map((e) => e.text), asking.terms.map((t) => t.name),
  'each row is headed with its choice\'s words, in the choices\' order');
assert.equal(onWall.all().filter((e) => e.classList.contains('terms-card')).length, 1, 'one card, on the note asking');
assert.deepEqual(rows(onWall.querySelector<FakeElement>('.terms-card')), rows(atCounter), 'the card is the counter\'s, fed by the same fields');
assert.ok(rows(atCounter).length === asking.terms.length, 'a row for each term');
assert.deepEqual(onWall.all().flatMap((e) => (e.dataset['action'] === 'note_term' ? [e.text] : [])), asking.terms.map((t) => t.name),
  'and a choice for each term');
assert.equal(onWall.querySelector<FakeElement>('.terms-card')?.parent?.kids.at(-1), onWall.querySelector<FakeElement>('.terms-card'), 'and on the wall it is the last thing in the note\'s asking, under the choices');
assert.ok(!onWall.all().some((e) => e.classList.contains('case-slot')), 'the wall card is not a case slot: the room swaps the counter\'s');
