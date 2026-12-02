// The calendar's week, from captured API output: before the week loads, today and the days the waits name with each
// commission's deadline pinned on its day; once it loads, the API's three certain days upright and four rumoured days,
// who is expected, and a deadline past the week after a gap. Nothing the API does not name.
import assert from 'node:assert/strict';
import type { ScheduleView, StateView } from '../../src/api';
import { drawCalendar, weekOf } from '../../src/counter/calendar';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import { counterFrom } from '../../src/counter/facts';
import { loadOptions } from '../../src/counter/time/waits';
import bryonyState from './fixtures/bryony_state.json';
import dueToday from './fixtures/state_commission_due_today.json';
import emptyCounter from './fixtures/empty_counter.json';
import scheduleOne from './fixtures/schedule/day_one.json';
import scheduleThirtyFive from './fixtures/schedule/day_thirty_five.json';
import waitableOne from './fixtures/waitable_day_one.json';

const json = (body: unknown): typeof fetch => async () => new Response(JSON.stringify(body), { status: 200 });
const options = await loadOptions(1, json(waitableOne));

const morning = counterFrom(bryonyState as StateView);
assert.deepEqual(weekOf(morning, []).map((s) => [s.weekday, s.today]), [['Monday', true]], 'before the waits load, today alone');

const named = weekOf(morning, options);
assert.deepEqual(named.map((s) => [s.weekday, s.date]), [['Monday', '2 February'], ['Tuesday', '3 February']]);
assert.deepEqual(named[1]?.events, ['The carter'], 'the carter is on the day he arrives');
assert.ok(named.every((s) => s.pins.length === 0), 'no commission, no pin');

const owed = counterFrom(emptyCounter.state as StateView);
const pinned = weekOf(owed, options);
assert.deepEqual(pinned.map((s) => s.weekday), ['Monday', 'Tuesday', 'Saturday']);
assert.deepEqual(pinned[2]?.pins, ['Bryony Teale'], 'the deadline is a pin on its day; nothing owed yet, so only her name');
assert.deepEqual(pinned.map((s) => s.afterGap), [false, false, true], 'the days between are marked, not made up');

// The week from the API.
const one = scheduleOne as ScheduleView;
const week = weekOf(morning, options, one);
assert.deepEqual(week.map((s) => [s.number, s.kind]),
  [[1, 'certain'], [2, 'certain'], [3, 'certain'], [4, 'rumour'], [5, 'rumour'], [6, 'rumour'], [7, 'rumour']]);
assert.ok(week[0]?.today === true && week.slice(1).every((s) => !s.today));
assert.deepEqual(week[0]?.who.map((w) => [w.name, w.brings]), [['Bryony Teale', []], ['Wilf Saberton', ['eel']]],
  'who is expected, and what a trader brings');
assert.deepEqual(week[1]?.goods.map((g) => g.text), ['The carter: salt, spirits'], 'the carter with what he brings');
assert.deepEqual(week[1]?.events, [], 'an event whose goods are listed is not listed again');
assert.ok(week.slice(0, 3).every((s) => s.said.length === 0), 'nothing said on a certain day');
assert.ok(week.slice(3).every((s) => s.goods.length === 0), 'no arrivals on a rumoured day');
const said = one.rumoured.map((d) => d.rumours.map((r) => r.line.spans.map((x) => x.text).join('')));
assert.ok(said.flat().length > 0, 'the captured week has rumours to compare');
assert.deepEqual(week.slice(3).map((s) => s.said.map((x) => x.text)), said, 'each rumour on its day, as authored');
assert.equal(week[3]?.said[0]?.icon, 'fish');

// A deadline past the week follows after a gap.
const later = weekOf(owed, options, one);
assert.deepEqual(later.map((s) => s.number), [1, 2, 3, 4, 5, 6, 7, 13]);
assert.deepEqual([later[7]?.kind, later[7]?.afterGap, later[7]?.pins], ['named', true, ['Bryony Teale']]);

// A deadline inside the week is pinned on its square.
const thirtyFive = weekOf(counterFrom(dueToday as StateView), [], scheduleThirtyFive as ScheduleView);
assert.deepEqual(thirtyFive[0]?.pins, ['Lettice Crane', 'Abner Thew']);
assert.equal(thirtyFive.length, 7);

// Once the last years are paid, the walk's day says so and the days after it bring nothing. The captured day-one week
// with its second day marked as the API marks the walk's day and the days after emptied as the API empties them.
const walking: ScheduleView = {
  certain: one.certain.map((d, i) => (i === 0 ? d : { ...d, arrivals: [], expected: [], walk: i === 1 })),
  rumoured: one.rumoured.map((d) => ({ ...d, rumours: [], expected: [] })),
};
const walkWeek = weekOf(morning, options, walking);
assert.deepEqual(walkWeek.map((s) => s.walk), [false, true, false, false, false, false, false]);
assert.ok(walkWeek.slice(1).every((s) => s.goods.length === 0 && s.who.length === 0 && s.said.length === 0));
const elements = (e: FakeElement): FakeElement[] => e.kids.filter((k): k is FakeElement => typeof k !== 'string');
const walkDay = elements(elements(asFake(drawCalendar(asDoc(new FakeDocument()), morning, options, walking)))[1]!)[1]!;
assert.ok(walkDay.text.includes('You walk into the marsh.'), 'the walk is written on its day');
const days = elements(elements(asFake(drawCalendar(asDoc(new FakeDocument()), morning, options, walking)))[1]!);
assert.ok(days.slice(2).every((d) => !d.text.includes('Nothing heard')), 'no rumoured square after the walk says Nothing heard');
assert.ok(walkWeek.slice(2).every((s) => s.kind === 'certain'), 'the days after the walk are plain, not dashed rumour squares');
const withEvent = { ...walking, certain: walking.certain.map((d) => ({ ...d, day: { ...d.day, events: [{ id: 'carter', name: 'The carter' }] } })) } as ScheduleView;
assert.ok(weekOf(morning, options, withEvent).slice(1).every((s) => s.events.length === 0 && s.feast === null), 'no event or feast on the walk day or after it');
assert.equal(weekOf(morning, options, withEvent)[0]?.events.length, 1, 'but today keeps its event');
