// The calendar's week, from captured API output: today, the days the waits name, and each commission's deadline pinned
// on its day; nothing the API does not name.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { weekOf } from '../../src/counter/calendar';
import { counterFrom } from '../../src/counter/facts';
import { loadOptions } from '../../src/counter/time/waits';
import bryonyState from './fixtures/bryony_state.json';
import emptyCounter from './fixtures/empty_counter.json';
import waitableOne from './fixtures/waitable_day_one.json';

const json = (body: unknown): typeof fetch => async () => new Response(JSON.stringify(body), { status: 200 });
const options = await loadOptions(1, json(waitableOne));

const morning = counterFrom(bryonyState as StateView);
assert.deepEqual(weekOf(morning, []).map((s) => [s.weekday, s.today]), [['Monday', true]], 'before the waits load, today alone');

const week = weekOf(morning, options);
assert.deepEqual(week.map((s) => [s.weekday, s.date]), [['Monday', '2 February'], ['Tuesday', '3 February']]);
assert.deepEqual(week[1]?.events, ['The carter'], 'the carter is on the day he arrives');
assert.ok(week.every((s) => s.pins.length === 0), 'no commission, no pin');

const owed = counterFrom(emptyCounter.state as StateView);
const pinned = weekOf(owed, options);
assert.deepEqual(pinned.map((s) => s.weekday), ['Monday', 'Tuesday', 'Saturday']);
assert.deepEqual(pinned[2]?.pins, ['Bryony Teale'], 'the deadline is a pin on its day; nothing owed yet, so only her name');
assert.deepEqual(pinned.map((s) => s.afterGap), [false, false, true], 'the days between are marked, not made up');
