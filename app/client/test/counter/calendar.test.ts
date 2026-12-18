// The calendar's week, from captured API output: before the week loads, today and the days the waits name with each
// commission's deadline pinned on its day; once it loads, the API's three certain days upright and four rumoured days,
// who is expected, and a deadline past the week after a gap. Nothing the API does not name.
import assert from 'node:assert/strict';
import type { ScheduleView, StateView } from '../../src/api';
import { drawCalendar, weekOf } from '../../src/counter/calendar';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import { counterFrom } from '../../src/counter/facts';
import { drawWaits } from '../../src/counter/time/wait-panel';
import { loadOptions } from '../../src/counter/time/waits';
import bryonyState from './fixtures/bryony_state.json';
import dueToday from './fixtures/state_commission_due_today.json';
import emptyCounter from './fixtures/empty_counter.json';
import scheduleOne from './fixtures/schedule/day_one.json';
import scheduleThirtyFive from './fixtures/schedule/day_thirty_five.json';
import waitableOne from './fixtures/waitable_day_one.json';
import previewCarter from './fixtures/wait_preview_carter.json';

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
assert.deepEqual(pinned[2]?.pins, ['Bryony Teale · Sleep tea'], 'the deadline is a pin on its day, naming her and what she is owed');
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
assert.deepEqual(week[3]?.said, []);

// Before an ending, a rumoured day with nothing said still says so; once one is fixed the rumoured days say nothing at
// all (the date and the moon), keyed on the ending being fixed and never on the list being empty.
const unsaid = { ...one, rumoured: one.rumoured.map((d) => ({ ...d, rumours: [] })) } as ScheduleView;
const rumourLis = (counter: typeof morning) => asFake(drawCalendar(asDoc(new FakeDocument()), counter, options, unsaid)).querySelectorAll<FakeElement>('li.rumour');
assert.ok(rumourLis(morning).some((li) => li.text.includes('Nothing heard')), 'before an ending, an empty rumoured day says Nothing heard');
const fixed = rumourLis({ ...morning, endingFixed: true });
assert.equal(fixed.length, 4, 'the rumoured days are still drawn once an ending is fixed');
assert.ok(fixed.every((li) => !li.text.includes('Nothing heard') && li.querySelectorAll<FakeElement>('.said').length === 0), 'a fixed ending leaves them silent');
assert.ok(fixed.every((li) => li.querySelectorAll<FakeElement>('.date').length === 1), 'but the date stays');

// A rumour says who told it, under the day's rule and below its faces; the day a rumour has no word has neither.
const speakers = one.rumoured.map((d) => d.rumours.map((r) => r.line.speaker.name));
assert.ok(speakers.flat().length > 0 && speakers.flat().every((n) => n !== null && n.includes(' ')), 'the captured rumours name their speakers in full');
assert.deepEqual(week.slice(3).map((s) => s.said.map((x) => x.by)), speakers, 'each rumour carries its speaker as served');
const drawnWeek = asFake(drawCalendar(asDoc(new FakeDocument()), morning, options, one)).querySelectorAll<FakeElement>('li.leaf');
const told = one.rumoured.flatMap((d, i) => (d.rumours.length === 0 ? [] : [[drawnWeek[3 + i]!, d.rumours[0]!.line.speaker.name!] as const]));
assert.ok(told.length > 0, 'the captured week has a told rumour to draw');
for (const [li, name] of told) {
  const heard = li.querySelectorAll<FakeElement>('.heard');
  assert.equal(heard.length, 1, 'the rumours of a day share one rule');
  assert.ok(heard[0]!.text.includes(`${name} says`), `the rumour names ${name}`);
  assert.ok(li.kids.indexOf(heard[0]!) > Math.max(-1, ...li.querySelectorAll<FakeElement>('.who').map((who) => li.kids.indexOf(who))), 'the rule is below the faces');
  assert.ok(li.querySelectorAll<FakeElement>('.who').every((who) => who.querySelectorAll<FakeElement>('.by').length === 0), 'no face is given the saying');
}
const nothing = drawnWeek.filter((li) => li.text.includes('Nothing heard'));
assert.ok(nothing.length > 0, 'the captured week has a day with nothing heard');
assert.ok(nothing.every((li) => li.querySelectorAll<FakeElement>('.heard').length === 0 && li.querySelectorAll<FakeElement>('.by').length === 0), 'nothing heard has no rule and no label');
const shopTold = structuredClone(one) as ScheduleView;
shopTold.rumoured.find((d) => d.rumours.length > 0)!.rumours[0]!.line.speaker = { kind: 'shop', id: null, name: null };
const shopHeard = asFake(drawCalendar(asDoc(new FakeDocument()), morning, options, shopTold)).querySelectorAll<FakeElement>('.heard')[0]!;
assert.equal(shopHeard.querySelectorAll<FakeElement>('.by').length, 0, 'a line the shop tells is drawn with no name and no label');
assert.ok(shopHeard.text.length > 0, 'and is still drawn');

// A deadline past the week follows after a gap.
const later = weekOf(owed, options, one);
assert.deepEqual(later.map((s) => s.number), [1, 2, 3, 4, 5, 6, 7, 13]);
assert.deepEqual([later[7]?.kind, later[7]?.afterGap, later[7]?.pins], ['named', true, ['Bryony Teale · Sleep tea']]);

// A deadline inside the week is pinned on its square.
const thirtyFive = weekOf(counterFrom(dueToday as StateView), [], scheduleThirtyFive as ScheduleView);
assert.deepEqual(thirtyFive[0]?.pins, ['Lettice Crane']);
const keptWords = (scheduleThirtyFive as ScheduleView).certain[2]!.rumours.map((r) => r.line.spans.map((x) => x.text).join(''));
assert.ok(keptWords.length > 0, 'the captured week has a rumour on a day that has turned certain');
assert.deepEqual([thirtyFive[2]?.kind, thirtyFive[2]?.said.map((x) => x.text)], ['certain', keptWords], 'a rumour stays on its day once the day is certain');
const keptSquare = asFake(drawCalendar(asDoc(new FakeDocument()), counterFrom(dueToday as StateView), [], scheduleThirtyFive as ScheduleView)).querySelectorAll<FakeElement>('li.leaf')[2]!;
assert.ok(keptSquare.text.includes(keptWords[0]!) && !keptSquare.text.includes('Nothing heard'), 'and is drawn in its upright square');
assert.deepEqual(thirtyFive[2]?.pins, ['Abner Thew']);
assert.equal(thirtyFive.length, 7);

// Once the last years are paid the API serves the whole week as certain days, the walk's day marked and it and the days
// after it emptied (no arrivals, who, event or feast): the captured day-one week, so marked, is drawn as it comes.
const emptied = (d: ScheduleView['certain'][number], i: number) =>
  ({ ...d, arrivals: [], expected: [], walk: i === 1, day: { ...d.day, events: [], feast: null } });
const weekDays = [...scheduleOne.certain, ...scheduleOne.rumoured.map((d) => ({ ...d, arrivals: [], walk: false }))];
const walking = { certain: weekDays.map((d, i) => (i === 0 ? d : emptied(d as ScheduleView['certain'][number], i))), rumoured: [] } as ScheduleView;
const walkWeek = weekOf(morning, options, walking);
assert.deepEqual(walkWeek.map((s) => s.walk), [false, true, false, false, false, false, false]);
assert.ok(walkWeek.every((s) => s.kind === 'certain'), 'every day of the walk week is a plain square');
const elements = (e: FakeElement): FakeElement[] => e.kids.filter((k): k is FakeElement => typeof k !== 'string');
const days = elements(elements(asFake(drawCalendar(asDoc(new FakeDocument()), morning, options, walking)))[1]!);
assert.ok(days[1]!.text.includes('You walk into the marsh.'), 'the walk is written on its day');
assert.ok(days.every((d) => !d.text.includes('Nothing heard')), 'no square says Nothing heard');

// A deadline is composed from the ledger, so the page leaves it off the walk's day and after it.
const walkToday = { ...scheduleThirtyFive, certain: scheduleThirtyFive.certain.map((d, i) => ({ ...d, walk: i === 0 })) } as ScheduleView;
assert.deepEqual(weekOf(counterFrom(dueToday as StateView), [], walkToday)[0]?.pins, []);

// The legend names a deadline only when a day in view carries one.
const legend = (counter: typeof morning, schedule: ScheduleView) => asFake(drawCalendar(asDoc(new FakeDocument()), counter, options, schedule)).kids
  .filter((k): k is FakeElement => typeof k !== 'string')[0]!;
assert.ok(!legend(morning, one).text.includes('deadline'), 'no deadline in view, no deadline chip');
assert.ok(legend(morning, one).text.includes('Rumour in italics'), 'the other chips stay');
assert.ok(legend(counterFrom(dueToday as StateView), scheduleThirtyFive as ScheduleView).text.includes('deadline'), 'a deadline in the week shows the chip');
assert.ok(legend(owed, one).text.includes('deadline'), 'a deadline past the week, drawn after the gap, shows it too');

// With no wait on offer the panel has no heading either.
assert.equal(asFake(drawWaits(asDoc(new FakeDocument()), 1, [], [], [], 1, async () => undefined as never)).kids.length, 0);

// A row draws its day from the list; opening it asks for the days that pass, and a preview that cannot be had leaves the list.
const askedFor: string[] = [];
const panel = asFake(drawWaits(asDoc(new FakeDocument()), 1, options, [], [], 1, async () => undefined as never,
  async (input) => { askedFor.push(String(input)); return new Response(JSON.stringify(previewCarter), { status: 200 }); }));
assert.deepEqual(askedFor, [], 'listing the rows asks for no preview');
const row = panel.all().find((e) => e.clickers.length > 0)!;
row.click();
await new Promise((resolve) => setTimeout(resolve, 0));
assert.deepEqual(askedFor, ['/api/saves/1/wait-preview?target=carter']);
assert.ok(panel.text.includes('Days that pass') && panel.text.includes('Monday 2 February'), 'the opened row lists the days the preview names');
