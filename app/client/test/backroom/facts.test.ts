// What the back room says, from states captured off the running API (counter/fixtures/capture.py): Wat's night with
// Kit's keeping owed, the state after it is tied, and Michaelmas night with Kit's ring slack and then renewed.
import assert from 'node:assert/strict';
import type { CallWorkView, CommandResult, StateView } from '../../src/api';
import { backRoomFrom, callFacts, markText, ringFacts, yearsAfterText } from '../../src/backroom/facts';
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
assert.deepEqual(room.work, [{
  visit: 'wat_kit_renewal', tie: { kind: 'thread', visit: 'wat_kit_renewal' }, threading: 'kit_keeping', guided: true,
  title: "Kit's keeping", who: 'Wat Fenner', due: 'By Saturday 14 February', price: 'Takes 6 hours · costs 3 years · The water mark sticks at the next chalk · '
    + 'After this, 3 years spent.', years: 3,
  workable: true,
}]);
assert.equal(room.years, '0 years spent');

// The water mark at the next chalk, from the API's `sticks_mark`: a working sticks it, and a releasing says whether it
// still does; with no reading coming, nothing is said.
assert.equal(markText(false, false), 'The water mark still moves at the next chalk');
assert.equal(markText(true, true), 'The water mark still sticks at the next chalk');
assert.equal(markText(false, true), 'The water mark moves at the next chalk');
assert.equal(markText(null, false), null);

// The price shown is the API's own: the night's hours and the next keeping's years, never worked out on the page.
const [work] = before.night_work;
assert.ok(work !== undefined && work.years === before.costs.next_keeping_years && work.hours === before.hours_left);

// The working that brings the years to the limit says so on its price, from the API's `takes_last_years`.
const walks = backRoomFrom({ ...before, costs: { ...before.costs, takes_last_years: true, room_after_next: null } });
assert.equal(walks.work[0]?.price, 'Takes 6 hours · costs 3 years · The water mark sticks at the next chalk · '
  + 'This working takes your last years. At dawn you walk into the marsh.');

// Every other one says the years spent once it is paid, from the API's `years_after_next`, and how many more fit
// before the one that takes the last years only when the API sets `room_after_next`; the one that takes them says
// only that.
const near = (years: number, left: number | null, last = false) =>
  yearsAfterText({ ...before.costs, years_after_next: years, room_after_next: left, takes_last_years: last });
assert.equal(near(42, 0), 'After this, 42 years spent. The next working takes your last years.');
assert.equal(near(33, 1), 'After this, 33 years spent. There is room for one more working before the one that takes your last years.');
assert.equal(near(25, 2), 'After this, 25 years spent. There is room for two more workings before the one that takes your last years.');
assert.equal(near(18, null), 'After this, 18 years spent.');
assert.equal(near(52, null, true), null);

// Tied: the work leaves the table, the years are paid, and the ring still hangs tight (renewed early, it changes nothing).
const done = backRoomFrom(after);
assert.deepEqual(done.work, []);
assert.equal(done.years, '3 years spent');
assert.deepEqual(done.rings, room.rings);
assert.equal(backRoomFrom({ ...after, costs: { ...after.costs, years_spent: 1 } }).years, '1 year spent');

// From its due day a ring sags, says how long it holds, and its frame offers renewing at the API's price; a face is drawn
// only for someone with a portrait.
const slackState = slackNight as StateView;
const [slack] = backRoomFrom(slackState).rings;
assert.deepEqual(slack, {
  ring: 'kit', name: "Kit's keeping", slack: true, state: 'slack till Friday 2 October', face: null, who: 'Wat Fenner',
  renew: {
    tie: { kind: 'renew', ring: 'kit' }, threading: 'kit_keeping', title: "Kit's keeping", who: 'Wat Fenner',
    due: 'Gives way after Friday 2 October',
    price: 'Takes 6 hours · costs 3 years · The water mark sticks at the next chalk · After this, 3 years spent.', workable: true, guided: true,
  },
});
const [slackRing] = slackState.wall;
assert.ok(slackRing !== undefined && slackRing.renewal !== null);
assert.equal(slackRing.renewal.years, slackState.costs.next_keeping_years, 'the price is the next keeping, from the API');
assert.equal(ringFacts({ ...slackRing, asked_by: { ...slackRing.asked_by, portrait: 'kit' } }, slackState.costs).face, 'kit');
const paid = ringFacts(slackRing, { ...slackState.costs, years_spent: 3 });
assert.equal(paid.renew?.guided, false, 'once a keeping is paid, a renewal plays without the guided First');
assert.equal(ringFacts({ ...slackRing, renewal: { ...slackRing.renewal, workable: false } }, slackState.costs).renew?.workable, false);

// Renewed: the ring hangs tight again a year on, the years are paid, and nothing is offered to renew.
const renewedState = (renewed as CommandResult).state;
assert.deepEqual(backRoomFrom(renewedState).rings.filter((r) => r.ring === 'kit').map((r) => [r.slack, r.state, r.renew]),
  [[false, 'tight till Michaelmas', null]]);
assert.equal(backRoomFrom(renewedState).years, '3 years spent');

// The ledger note for a diagnosis owed a keeping says so; one owed nothing yet says nothing.
const notes = before.ledger.map(noteOf);
assert.deepEqual(notes.map((n) => [n.visit, n.owes]), [['bryony_gran_tired', null], ['wat_kit_renewal', 'Keeping owed']]);

// Staying up is offered at night with its price said before the player commits, and not at all off the night.
assert.deepEqual(room.stayUp, { title: "Stay up: costs a night's sleep", price: "Buys 6 more hours · You'll sleep through tomorrow morning",
  later: room.stayUp?.later ?? '', workable: true });
assert.equal(backRoomFrom({ ...before, stay_up: null }).stayUp, null);
assert.equal(backRoomFrom({ ...before, stay_up: { ...before.stay_up!, workable: false } }).stayUp?.workable, false);

// A calling back hangs with no due date (the API sends `due` and `holds_through` as null): the wall says so, it is never
// slack and it offers no renewal. The captured ring with those fields nulled stands in for it.
const [kit] = before.wall;
assert.ok(kit !== undefined);
const held = ringFacts({ ...kit, due: null, holds_through: null, is_due: false, renewal: null }, before.costs);
assert.deepEqual([held.state, held.slack, held.renew], ['no due date', false, null]);

// A lapsed calling that stays has no due day (the API sends `due` null and `stays_until` its last day, with the
// calendar's weekday): the slip names Wat and the last night, not a deadline.
const stays: CallWorkView = { visit: 'v', calling: 'c', ring: 'r', name: 'The band', villager: { id: 'wat', name: 'Wat Fenner', portrait: null },
  due: null, stays_until: { ...before.ledger[0]!.due, weekday: 'friday' }, hours: 6, years: 3, workable: true, sticks_mark: null };
const staysSlip = callFacts(stays, [], before.costs);
assert.deepEqual([staysSlip.who, staysSlip.due], ['Wat Fenner', 'Until Friday night']);
