// The church door's water mark: each reading written as moved or still, oldest first, and what a screen reader hears.
// From a captured state where a state is needed.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { chalkLabel, doorMarks, waterText } from '../../src/counter/room/chalk';
import bryonyState from './fixtures/bryony_state.json';

const chalk = counterFrom(bryonyState as StateView).chalk;
assert.ok(chalk !== null, 'the shipped calendar has water, so the door is chalked');
assert.equal(chalk.readings.length, 4, 'the door keeps four readings');
assert.deepEqual(doorMarks(chalk), chalk.readings.map((r) => (r.stuck ? 'still' : 'moved')));
assert.ok(chalkLabel(chalk).startsWith('Water mark: '), 'the door reads the way the room line does');

const stuck = { readings: [{ inches: 50, stuck: false }, { inches: 50, stuck: true }, { inches: 50, stuck: true }], weeks_stuck: 2, crowd: [] as ('waiting' | 'passing')[] };
assert.equal(chalkLabel(stuck), 'Water mark: still 2 Saturdays');
assert.equal(chalkLabel({ ...stuck, weeks_stuck: 1 }), 'Water mark: still 1 Saturday');
assert.equal(chalkLabel({ ...stuck, weeks_stuck: 0 }), 'Water mark: moved', 'a moving mark never says it stuck');

assert.equal(waterText(stuck), 'Water mark: still 2 Saturdays');
assert.equal(waterText({ readings: [], weeks_stuck: 0, crowd: [] }), null);
assert.equal(waterText(stuck, 'Thu: notice'), 'Water mark: still 2 Saturdays · Thu: notice', 'a known next visit folds into the line');
assert.equal(waterText({ ...stuck, weeks_stuck: 0 }, 'Thu: notice'), 'Water mark: moved · Thu: notice');

assert.deepEqual(doorMarks(stuck), ['moved', 'still', 'still']);
