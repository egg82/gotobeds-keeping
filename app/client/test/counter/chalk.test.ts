// The church door's water mark: each reading drawn as a chalk stroke, long if it moved and short if it stuck, oldest first, and what a screen reader hears.
// From a captured state where a state is needed.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import { chalkLabel, drawDoor, strokeLengths, waterText } from '../../src/counter/room/chalk';
import bryonyState from './fixtures/bryony_state.json';

const chalk = counterFrom(bryonyState as StateView).chalk;
assert.ok(chalk !== null, 'the shipped calendar has water, so the door is chalked');
assert.equal(chalk.readings.length, 4, 'the door keeps four readings');
assert.ok(chalkLabel({ ...chalk, seen: true }).startsWith('Water mark: '), 'the door reads the way the room line does');

const stuck = { readings: [{ inches: 50, stuck: false }, { inches: 50, stuck: true }, { inches: 50, stuck: true }], weeks_stuck: 2, seen: true, crowd: [] as ('waiting' | 'passing')[] };
assert.equal(chalkLabel(stuck), 'Water mark: stuck 2 Saturdays running');
assert.equal(chalkLabel({ ...stuck, weeks_stuck: 1 }), 'Water mark: stuck last time');
assert.equal(chalkLabel({ ...stuck, weeks_stuck: 0 }), 'Water mark: moved last time', 'a moving mark never says it stuck');

const unseen = { ...stuck, seen: false };
assert.equal(chalkLabel(unseen), 'The church door', 'the door names itself and says nothing of the water before a reading is seen');
assert.ok(!/stuck|moved|Saturday/.test(chalkLabel(unseen)));
assert.equal(asFake(drawDoor(asDoc(new FakeDocument()), unseen)).attrs['aria-label'], 'The church door');

assert.equal(waterText(stuck), 'Water mark: stuck 2 Saturdays running');
assert.equal(waterText({ readings: [], weeks_stuck: 0, seen: true, crowd: [] }), null);
assert.equal(waterText({ ...stuck, seen: false }), null, 'no real reading yet: no row, whatever the door shows');
assert.equal(waterText(stuck, 'Thu: notice'), 'Water mark: stuck 2 Saturdays running · Thu: notice', 'a known next visit folds into the line');
assert.equal(waterText({ ...stuck, weeks_stuck: 0 }, 'Thu: notice'), 'Water mark: moved last time · Thu: notice');

assert.deepEqual(strokeLengths(stuck), ['long', 'short', 'short'], 'a moved reading is long and a still one short');
const mixed = { ...stuck, readings: [{ inches: 40, stuck: false }, { inches: 46, stuck: false }, { inches: 46, stuck: true }, { inches: 46, stuck: true }] };
assert.deepEqual(strokeLengths(mixed), ['long', 'long', 'short', 'short']);

const door = asFake(drawDoor(asDoc(new FakeDocument()), chalk));
assert.equal(door.querySelectorAll('.stroke').length, 4, 'four strokes, one per reading');
assert.equal(door.querySelectorAll('.mark').length, 0, 'no words are stacked on the door');
assert.deepEqual(door.querySelectorAll<FakeElement>('.stroke').map((s) => s.classList.contains('short')), chalk.readings.map((r) => r.stuck), 'short exactly where the reading stuck');
assert.equal(door.attrs['aria-label'], chalkLabel(chalk), 'the label is the one the state earns');
const seenDoor = asFake(drawDoor(asDoc(new FakeDocument()), { ...chalk, seen: true }));
assert.equal(seenDoor.attrs['aria-label'], chalkLabel({ ...chalk, seen: true }), 'the readings stay in the label once seen');
