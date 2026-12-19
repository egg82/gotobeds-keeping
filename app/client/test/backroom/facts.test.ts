// What the back room says, from states captured off the running API (counter/fixtures/capture.py): Wat's night with
// Kit's keeping owed, the state after it is tied, and Michaelmas night with Kit's ring slack and then renewed.
import assert from 'node:assert/strict';
import type { CallWorkView, CommandResult, StateView } from '../../src/api';
import { backRoomFrom, callFacts, ringFacts } from '../../src/backroom/facts';
import { markText, yearsAfterParts } from '../../src/backroom/price';
import { said, shown } from '../figures';
import { noteOf } from '../../src/counter/talk/ledger';
import night from './fixtures/night_at_wat.json';
import tied from './fixtures/thread_tied.json';
import slackNight from './fixtures/night_slack_kit.json';
import renewed from './fixtures/renewed_kit.json';

const before = night as StateView;
const after = (tied as CommandResult).state;

const room = backRoomFrom(before);
assert.deepEqual(room.rings, [{ ring: 'kit', name: "Kit's keeping", slack: false, state: 'tight till Michaelmas', face: null, who: 'Wat Fenner',
  renew: null }]);
assert.deepEqual(room.work.map((w) => ({ ...w, price: shown(w.price), said: said(w.price) })), [{
  visit: 'wat_kit_renewal', tie: { kind: 'thread', visit: 'wat_kit_renewal' }, threading: 'kit_keeping', first: true,
  title: "Kit's keeping", who: 'Wat Fenner', due: 'By Saturday 14 February',
  price: 'Takes 6 h · −3 years · Holds till Tuesday 29 September · The church door\'s water mark will stay still on Saturday 14 February · Years spent 0 → 3',
  said: 'Takes 6 hours. Costs 3 years. Holds till Tuesday 29 September. The church door\'s water mark will stay still on Saturday 14 February. Years spent: 0, then 3', sidePrice: null, years: 3,
  workable: true,
  why: null,
}]);
assert.equal(shown(room.years), '0 years spent');
assert.equal(said(room.years), '0 years spent');

// The church door's next reading, from the API's `sticks_mark`: a working sticks it, and a releasing says whether it
// still does; with no reading coming, nothing is said.
const saturday = { ...before.ledger[0]!.due, weekday: 'saturday', day_of_month: 21, month: 3, years_ahead: 0 };
assert.equal(markText(false, false, saturday, false), 'The church door\'s water mark will move on Saturday 21 March all the same');
assert.equal(markText(true, true, saturday, false), 'The church door\'s water mark will stay still on Saturday 21 March all the same');
assert.equal(markText(false, true, saturday, false), 'The church door\'s water mark will move on Saturday 21 March');
assert.equal(markText(true, false, saturday, false), 'The church door\'s water mark will stay still on Saturday 21 March');
assert.equal(markText(null, false, null, false), null);
// A working that turns the week's "will stay still" to a move, from the API's `flips_mark`, says so (#977).
assert.equal(markText(false, true, saturday, true), 'The church door\'s water mark will move on Saturday 21 March after all');

// The price shown is the API's own: the night's hours and the next keeping's years, never worked out on the page.
const [work] = before.night_work;
assert.ok(work !== undefined && work.years === before.costs.next_keeping_years && work.hours === before.hours_left);

// The working that brings the years to the limit says so on its price, from the API's `takes_last_years`.
const walks = backRoomFrom({ ...before, costs: { ...before.costs, takes_last_years: true, room_after_next: null } });
assert.equal(shown(walks.work[0]!.price), 'Takes 6 h · −3 years · Holds till Tuesday 29 September · The church door\'s water mark will stay still on Saturday 14 February · '
  + 'This working takes your last years. At dawn you walk into the marsh.');

// Every other one says the years spent once it is paid, from the API's `years_after_next`, and how many more fit
// before the one that takes the last years only when the API sets `room_after_next`; the one that takes them says
// only that.
const near = (years: number, left: number | null, last = false) =>
  yearsAfterParts({ ...before.costs, years_spent: 3, years_after_next: years, room_after_next: left, takes_last_years: last });
assert.equal(shown(near(42, 0)), 'Years spent 3 → 42 · The next working takes your last years.');
assert.equal(shown(near(33, 1)), 'Years spent 3 → 33 · 1 working to spare');
assert.equal(shown(near(25, 2)), 'Years spent 3 → 25 · 2 workings to spare');
assert.equal(said(near(25, 2)), 'Years spent: 3, then 25. Room for two more workings before the one that takes your last years');
assert.equal(shown(near(18, null)), 'Years spent 3 → 18');
assert.deepEqual(near(52, null, true), []);

// Tied: the work leaves the table, the years are paid, and the ring still hangs tight (renewed early, it changes nothing).
const done = backRoomFrom(after);
assert.deepEqual(done.work, []);
assert.equal(said(done.years), '3 years spent');
assert.deepEqual(done.rings, room.rings);
assert.equal(said(backRoomFrom({ ...after, costs: { ...after.costs, years_spent: 1 } }).years), '1 year spent');

// From its due day a ring sags, says how long it holds, and its frame offers renewing at the API's price; the face is the kept person's,
// drawn only for someone with a portrait.
const slackState = slackNight as StateView;
const [slack] = backRoomFrom(slackState).rings;
assert.deepEqual({ ...slack, renew: slack?.renew && { ...slack.renew, price: shown(slack.renew.price) } }, {
  ring: 'kit', name: "Kit's keeping", slack: true, state: 'slack till Friday 2 October', face: null, who: 'Wat Fenner',
  renew: {
    ring: 'kit', title: "Kit's keeping", who: 'Wat Fenner',
    due: 'Gives way after Friday 2 October',
    price: 'Takes 6 h · −3 years · The church door\'s water mark will stay still on Saturday 3 October · Years spent 0 → 3', workable: true, refused: null, line: "You'll tie the same knots again, in the same places.", givesWay: 'If it gives way, Kit starts growing again.', night: true,
  },
});
const [slackRing] = slackState.wall;
assert.ok(slackRing !== undefined && slackRing.renewal !== null);
assert.equal(slackRing.renewal.years, slackState.costs.next_keeping_years, 'the price is the next keeping, from the API');
assert.equal(slackRing.asked_by.portrait, 'wat');
assert.equal(ringFacts(slackRing, slackState.costs).face, null, "the patron's face is never the ring's");
assert.equal(ringFacts({ ...slackRing, kept: { id: 'nan', name: 'Nan Teale', called: 'Nan', portrait: 'nan' } }, slackState.costs).face, 'nan');
assert.equal(ringFacts({ ...slackRing, renewal: { ...slackRing.renewal, workable: false } }, slackState.costs).renew?.workable, false);

// Renewed: the ring hangs tight again a year on (its date says so), the years are paid, and nothing is offered to renew.
const renewedState = (renewed as CommandResult).state;
assert.deepEqual(backRoomFrom(renewedState).rings.filter((r) => r.ring === 'kit').map((r) => [r.slack, r.state, r.renew]),
  [[false, 'tight till Michaelmas next year', null]]);
assert.equal(said(backRoomFrom(renewedState).years), '3 years spent');

// The ledger note for a diagnosis owed a keeping says so.
const notes = before.ledger.map((e, i) => noteOf(e, i));
assert.deepEqual(notes.map((n) => [n.visit, n.owes]), [['wat_kit_renewal', "Kit's keeping owed"]]);

// Staying up is offered at night with its price said before the player commits, and not at all off the night.
assert.deepEqual(room.stayUp && { ...room.stayUp, price: shown(room.stayUp.price) },
  { price: "+6 h · You'll sleep through tomorrow morning", later: room.stayUp?.later ?? '', why: null, workable: true });
assert.equal(said(room.stayUp!.price), "Buys 6 more hours. You'll sleep through tomorrow morning");
assert.equal(backRoomFrom({ ...before, stay_up: null }).stayUp, null);
assert.equal(backRoomFrom({ ...before, stay_up: { ...before.stay_up!, workable: false } }).stayUp?.workable, false);

// A calling back hangs with no due date (the API sends `due` and `holds_through` as null): the wall says so, it is never
// slack and it offers no renewal. The captured ring with those fields nulled stands in for it.
const [kit] = before.wall;
assert.ok(kit !== undefined);
const held = ringFacts({ ...kit, due: null, holds_through: null, is_due: false, renewal: null }, before.costs);
assert.deepEqual([held.state, held.slack, held.renew], ['no due date', false, null]);

// A ring the shopkeeper chose to let give way (the API's `let_lapse`, with no renewal) says the day it gives way, tight or
// slack, and offers nothing to renew.
const chosen = ringFacts({ ...slackRing, let_lapse: true, renewal: null }, slackState.costs);
assert.deepEqual([chosen.state, chosen.renew], ['gives way after Friday 2 October', null]);
assert.equal(ringFacts({ ...kit, let_lapse: true, renewal: null }, before.costs).state, 'gives way after Friday 2 October');

// A lapsed calling that stays has no due day (the API sends `due` null and `stays_until` its last day, with the
// calendar's weekday): the slip names Wat and the last night, not a deadline.
const stays: CallWorkView = { visit: 'v', calling: 'c', ring: 'r', name: 'The band', left_with_you: 'the band', villager: { id: 'wat', name: 'Wat Fenner', called: 'Wat', portrait: null },
  due: null, stays_until: { ...before.ledger[0]!.due, weekday: 'friday' },
  let_go: { promise_broken: false, ordinary_customer: false, ring: 'The band', promise: null, no_second_chance: null }, hours: 6, years: 3, workable: true, refused: null, sticks_mark: null, mark_on: null, flips_mark: false,
  first: true };
const staysSlip = callFacts(stays, [], before.costs, null);
assert.deepEqual([staysSlip.who, staysSlip.due], ['Wat Fenner', 'Lapsed · can still be called back until Friday night']);
assert.deepEqual(staysSlip.letGo, { visit: 'v', first: 'Wat', view: { promise_broken: false, ordinary_customer: false, ring: 'The band', promise: null, no_second_chance: null } });
