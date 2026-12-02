// The church door's water mark: the API's readings written in feet and inches, oldest first, and what a screen reader
// hears. From a captured state where a state is needed.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { chalkLabel, feetText, waterText } from '../../src/counter/room/chalk';
import bryonyState from './fixtures/bryony_state.json';

assert.equal(feetText(58), '4′10″');
assert.equal(feetText(60), '5′0″');
assert.equal(feetText(7), '0′7″');

const chalk = counterFrom(bryonyState as StateView).chalk;
assert.ok(chalk !== null, 'the shipped calendar has water, so the door is chalked');
assert.equal(chalk.readings.length, 4, 'the door keeps four readings');
assert.equal(chalkLabel(chalk), `The church door, chalked ${chalk.readings.map((r) => feetText(r.inches)).join(', ')}`);

const stuck = { readings: [{ inches: 50, stuck: false }, { inches: 50, stuck: true }, { inches: 50, stuck: true }], weeks_stuck: 2 };
assert.equal(chalkLabel(stuck), 'The church door, chalked 4′2″, 4′2″, 4′2″; the last 2 readings did not move');
assert.equal(chalkLabel({ ...stuck, weeks_stuck: 1 }), 'The church door, chalked 4′2″, 4′2″, 4′2″; the last reading did not move');

assert.equal(waterText(stuck), 'Water mark 4′2″ · stuck 2 weeks');
assert.equal(waterText({ ...stuck, weeks_stuck: 1 }), 'Water mark 4′2″ · stuck 1 week');
assert.equal(waterText({ ...stuck, weeks_stuck: 0 }), 'Water mark 4′2″', 'a moving mark never says it stuck');
assert.equal(waterText({ readings: [], weeks_stuck: 0 }), null);
assert.equal(waterText(stuck, 'Thu: notice'), 'Water mark 4′2″ · stuck 2 weeks · Thu: notice', 'a known next visit folds into the line');
assert.equal(waterText({ ...stuck, weeks_stuck: 0 }, 'Thu: notice'), 'Water mark 4′2″ · Thu: notice');
