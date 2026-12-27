import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { labelOf } from '../../src/actions/vocabulary';
import { counterFrom, dayFactsOf, dayText, hoursFigure, landsText, shortDayText, slotPhrase, takesFigure } from '../../src/counter/facts';

const base: StateView = {
  save_id: 3, commands: 0, day: 0, month: 2, day_of_month: 2, weekday: 'monday',
  feast: { id: 'candlemas', name: 'Candlemas', hour: null }, village_names: ['Carter'], moon: 'waning_gibbous', season: 'winter', weather: null,
  slot: 'morning', slot_closed: false, hours_left: 4, counter: null, ledger: [], lapsed: [], stock: [], recipes: [], sourcing: [],
  wall: [], night_work: [], release_work: [], call_work: [], forget_work: [], stay_up: null, night_taken_by: null, trust: [],
  costs: { years_spent: 0, next_keeping_years: 3, years_limit: 45, takes_last_years: false, years_after_next: 3, room_after_next: null, mornings_slept: 0, sleep_band: 0, memories_spent: 0, next_memory: null, forgot_ebba: false, kept_label: null,
    blank_line: { id: 'blank_jar_tap', speaker: { kind: 'shop', id: null, name: null }, mood: 'neutral', backdrop: null, light: null, figures: [], spans: [{ text: 'The label is blank.', cue: null, points_at: [] }] } },
  chalk: null, dressing: {}, figures: [], assessor: null,
  you: { name: null, gender: null, genders: ['she', 'he', 'they'], name_max: 24 }, opening: null,
  introductions: { on: false, step: null, greyed: [], tidy: null }, ending_fixed: false, end_card: null,
  offered_wait: null, week: [], week_cart: null, week_coming: null,
  slot_done: false, closing: null, shelves: [], wants: [],
  end_lands: { slot: 'afternoon', past_next: false, day: { day: 0, month: 2, day_of_month: 2, weekday: 'monday', years_ahead: 0, village_names: ['Carter'], feast: null, moon: null, season: 'winter', weather: null, events: [], closed: [] } },
};

const counter = counterFrom(base);
assert.equal(counter.day.weekday, 'Monday');
assert.deepEqual(counter.day.villageNames, ['Carter']);
assert.equal(counter.day.feast, 'Candlemas');
assert.equal(counter.day.moon, 'Waning gibbous');
assert.deepEqual([counter.day.season, counter.day.weather], ['winter', null]);
assert.equal(counter.slot.label, 'Morning');
assert.deepEqual(counter.blanks, { spent: 0, kept: null, forgotEbba: false, line: 'The label is blank.' });
const forgot = counterFrom({ ...base, costs: { ...base.costs, memories_spent: 4, forgot_ebba: true, kept_label: { name: 'Ebba' } } });
assert.deepEqual(forgot.blanks, { spent: 4, kept: { name: 'Ebba' }, forgotEbba: true, line: 'The label is blank.' }, 'the kept label rides with the blanks');
assert.equal(counter.visit, null, 'no beat at the counter is drawn as an empty counter');
assert.equal(counter.day.date, '2 February');
assert.equal(counter.day.number, 0);

const bare = counterFrom({ ...base, feast: null, village_names: [], moon: null });
assert.equal(bare.day.feast, null);
assert.equal(bare.day.moon, null, 'an absent moon is never guessed');
assert.equal(counterFrom({ ...base, moon: 'gibbous-ish' }).day.moon, null, 'a moon id the page does not know is drawn as absent');

assert.deepEqual(hoursFigure(counter.slot), { label: null, text: '4 h left', say: '4 hours left' });
assert.equal(hoursFigure({ ...counter.slot, hoursLeft: 1 })?.say, '1 hour left');
assert.equal(hoursFigure({ ...counter.slot, hoursLeft: 0 })?.text, '0 h left');
assert.equal(hoursFigure({ ...counter.slot, closed: true, hoursLeft: 0 }), null, 'a closed slot has no hours to show');
assert.deepEqual(takesFigure(1), { label: 'Takes', text: '1 h', say: 'Takes 1 hour' });

// A date in a later game year says so, in every wording of it.
const feb23 = { weekday: 'tuesday', day_of_month: 23, month: 2 };
assert.equal(dayText({ ...feb23, years_ahead: 0 }), 'Tuesday 23 February');
assert.equal(dayText({ ...feb23, years_ahead: 1 }), 'Tuesday 23 February next year');
assert.equal(dayText({ ...feb23, years_ahead: 2 }), 'Tuesday 23 February in 2 years');
assert.equal(dayText({ ...feb23, years_ahead: -1 }), 'Tuesday 23 February');
assert.equal(shortDayText({ ...feb23, years_ahead: 1 }), 'Tue 23 Feb next year');
assert.equal(dayFactsOf({ ...base, years_ahead: 1 }).date, '2 February next year');
assert.equal(counterFrom(base).day.date, '2 February');

// A wait landing later today names the slot by its own label; one landing on a later day names the day.
const today = counterFrom(base).day.number;
const thisAfternoon = landsText({ ...feb23, day: today, years_ahead: 0 }, 'afternoon', today);
assert.equal(labelOf('wait_offer', { event: 'The carter', day: thisAfternoon }), 'Wait for the carter: this afternoon');
// Every template that names the current slot reads it from one mapping on the slot's id.
assert.deepEqual(['morning', 'afternoon', 'night'].map(slotPhrase), ['this morning', 'this afternoon', 'tonight']);
assert.equal(landsText({ ...feb23, day: today, years_ahead: 0 }, 'night', today), 'tonight');
assert.equal(landsText({ ...feb23, day: today + 4, years_ahead: 0 }, 'morning', today), 'Tuesday 23 February');

const lands = (slot: 'morning' | 'afternoon' | 'night', past_next: boolean, day: Partial<StateView['end_lands']['day']>) =>
  counterFrom({ ...base, end_lands: { slot, past_next, day: { ...base.end_lands.day, ...day } } }).endLands;
assert.equal(lands('afternoon', false, {}), null, 'the next slot is not named');
assert.equal(lands('night', true, {}), 'night', 'a later slot today names the slot');
assert.equal(lands('morning', true, { day: 5, weekday: 'friday', day_of_month: 27, month: 3 }), 'Fri 27 Mar', 'a later day names the day');
assert.equal(lands('afternoon', true, { day: 5, weekday: 'friday', day_of_month: 27, month: 3 }), 'Fri 27 Mar, afternoon');
assert.deepEqual(['end_slot', 'end_slot_go'].map((id) => labelOf(id as 'end_slot', { slot: 'Night', lands: 'Thu 5 Feb' })), ['End night · to Thu 5\u00a0Feb', 'End night · to Thu 5\u00a0Feb']);
assert.equal(labelOf('end_slot_go', { slot: 'Night' }), 'End night', 'no landing named, no words added');
const dated = labelOf('end_slot_go', { slot: 'Morning', lands: 'Sun 15 Mar, night' });
assert.equal(dated, 'End morning · to Sun 15\u00a0Mar, night');
assert.equal(/\d /.test(dated.slice(dated.indexOf('Sun'))), false, 'the day number holds no breaking space before its month');
assert.equal(labelOf('end_slot', { slot: 'Night', lands: 'night' }), 'End night · to night');
