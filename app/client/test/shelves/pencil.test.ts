// The shelf's pencil line, drawn: a pair of neighbouring labels whose pieces meet gets a tick at the join, a row whose
// line is unbroken is marked whole and shows its clue, and moving a jar sends no command and tells the server nothing but
// the once, on the first tap, that the shelves' step was shown (the step the API serves as `tidy`, day one's included).
import assert from 'node:assert/strict';
import type { CommandResult } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { HOW, ShelvesSheet } from '../../src/counter/shelves/sheet';
import type { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, serve, stubObserver } from '../dom';
import emptyCounter from '../counter/fixtures/empty_counter.json';
import firstQuiet from '../intro/fixtures/first_quiet.json';

stubObserver();
const counter = counterFrom((emptyCounter as CommandResult).state);
const wire = serve();
const found: string[] = [];
const told: [string, unknown][] = [];
const doc = new FakeDocument();
const layer = new FakeElement('div', doc);
const stack = { pop() {}, kept() {} } as unknown as StateStack; // a stand-in -- the sheet only closes and says it changed
const record = (kind: string, payload: unknown) => {
  if (kind === 'find_clue') found.push((payload as { shelf: string }).shelf);
  else told.push([kind, payload]);
};
new ShelvesSheet(stack, counter, record).enter(asDom(layer));

const rows = layer.all().filter((e) => e.classList.contains('shelf-unit'));
const ebba = rows[1] as FakeElement; // marks 4 1 5 0 3 2 as found
const jars = () => ebba.all().filter((e) => e.classList.contains('jar'));
const marks = () => jars().map((j) => Number(/mark at (\d+) of/.exec(j.attrs['aria-label'] ?? '')?.[1]) - 1);
const ticks = () => ebba.all().filter((e) => e.classList.contains('join')).length;
const row = () => ebba.all().find((e) => e.classList.contains('shelf-row')) as FakeElement;
const swap = (a: number, b: number) => { jars()[a]?.click(); jars()[b]?.click(); };

assert.deepEqual(marks(), [4, 1, 5, 0, 3, 2]);
assert.equal(ticks(), 0, 'no pair meets as found');

swap(1, 2); // 4 5 1 0 3 2: the marks 4 and 5 now stand side by side
assert.deepEqual(marks(), [4, 5, 1, 0, 3, 2]);
assert.equal(ticks(), 1, 'the one pair that meets gets a tick');
assert.ok(jars()[1]?.all().some((e) => e.classList.contains('join')), 'on the right-hand label of the pair');
assert.ok(!row().classList.contains('in-order'), 'a pair is not a whole row');
assert.equal(ebba.all().filter((e) => e.classList.contains('shelf-clue')).length, 0, 'and shows no clue');

swap(1, 2); // back as found: the tick goes with the pair
assert.equal(ticks(), 0);

for (let i = 0; i < 6; i++) { const at = marks().indexOf(i); if (at !== i) swap(i, at); }
assert.deepEqual(marks(), [0, 1, 2, 3, 4, 5]);
assert.equal(ticks(), 5, 'every join of a whole row is ticked');
assert.ok(row().classList.contains('in-order'), 'an unbroken line darkens fully');
assert.equal(ebba.all().filter((e) => e.classList.contains('shelf-clue')).length, 1, 'and the clue slip shows');

assert.deepEqual(wire.posted, [], 'moving jars posts no command');
assert.deepEqual(found, ['ebba'], 'only the clue shown on the whole row is told, as before');
assert.deepEqual(told, [], 'a save whose shelves step is done tells nothing of it');
assert.ok(layer.all().some((e) => e.classList.contains('how') && e.text === HOW), 'and the sheet still says how the shelves work');

// Day one, nothing yet tidied: the first tap on a jar shows the step's line in the sheet and tells the server once.
const fresh = counterFrom((firstQuiet as CommandResult['state']));
const step = fresh.introductions.tidy;
assert.ok(step !== null && step.id === 'shelves' && fresh.day.number === 1, 'the API serves the step on day one');
const doc2 = new FakeDocument();
const layer2 = new FakeElement('div', doc2);
told.length = 0;
new ShelvesSheet(stack, fresh, record).enter(asDom(layer2));
const lines = () => layer2.all().filter((e) => e.classList.contains('intro-line'));
assert.equal(lines().length, 0, 'nothing is said before a jar is tapped');
const first = () => layer2.all().filter((e) => e.classList.contains('jar'));
(first()[0] as FakeElement).click();
assert.deepEqual(lines().map((l) => l.text), [step.line], 'the first tap says why');
assert.deepEqual(told, [['introduce', { intro: 'shelves' }]]);
(first()[1] as FakeElement).click();
(first()[0] as FakeElement).click();
assert.equal(lines().length, 1, 'and only the first');
assert.equal(told.length, 1, 'is told once');
wire.restore();
