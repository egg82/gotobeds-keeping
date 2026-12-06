// The church door's water mark: each reading drawn as a chalk stroke at its height, oldest first, and what a screen reader hears.
// From a captured state where a state is needed.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { FakeDocument, asDoc, asFake } from '../dom';
import { chalkLabel, drawDoor, strokeHeights, waterText } from '../../src/counter/room/chalk';
import bryonyState from './fixtures/bryony_state.json';

const chalk = counterFrom(bryonyState as StateView).chalk;
assert.ok(chalk !== null, 'the shipped calendar has water, so the door is chalked');
assert.equal(chalk.readings.length, 4, 'the door keeps four readings');
assert.ok(chalkLabel(chalk).startsWith('Water mark: '), 'the door reads the way the room line does');

const stuck = { readings: [{ inches: 50, stuck: false }, { inches: 50, stuck: true }, { inches: 50, stuck: true }], weeks_stuck: 2, crowd: [] as ('waiting' | 'passing')[] };
assert.equal(chalkLabel(stuck), 'Water mark: still 2 Saturdays');
assert.equal(chalkLabel({ ...stuck, weeks_stuck: 1 }), 'Water mark: still 1 Saturday');
assert.equal(chalkLabel({ ...stuck, weeks_stuck: 0 }), 'Water mark: moved', 'a moving mark never says it stuck');

assert.equal(waterText(stuck), 'Water mark: still 2 Saturdays');
assert.equal(waterText({ readings: [], weeks_stuck: 0, crowd: [] }), null);
assert.equal(waterText(stuck, 'Thu: notice'), 'Water mark: still 2 Saturdays · Thu: notice', 'a known next visit folds into the line');
assert.equal(waterText({ ...stuck, weeks_stuck: 0 }, 'Thu: notice'), 'Water mark: moved · Thu: notice');

assert.deepEqual(strokeHeights(stuck), [0.5, 0.5, 0.5], 'a door that never moved sits mid-row');
const risen = { ...stuck, readings: [{ inches: 40, stuck: false }, { inches: 46, stuck: false }, { inches: 46, stuck: true }, { inches: 52, stuck: false }] };
assert.deepEqual(strokeHeights(risen), [0, 0.5, 0.5, 1], 'a still reading repeats the height before it');

const door = asFake(drawDoor(asDoc(new FakeDocument()), chalk));
assert.equal(door.querySelectorAll('.stroke').length, 4, 'four strokes, one per reading');
assert.equal(door.querySelectorAll('.mark').length, 0, 'no words are stacked on the door');
assert.equal(door.attrs['aria-label'], chalkLabel(chalk), 'the readings stay in the label');
