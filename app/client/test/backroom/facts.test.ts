// What the back room says, from states captured off the running API (counter/fixtures/capture.py): Wat's night with
// Kit's keeping owed, and the state after it is tied.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { backRoomFrom, ringFacts } from '../../src/backroom/facts';
import { noteOf } from '../../src/counter/talk/ledger';
import night from './fixtures/night_at_wat.json';
import tied from './fixtures/thread_tied.json';

const before = night as StateView;
const after = (tied as CommandResult).state;

const room = backRoomFrom(before);
assert.deepEqual(room.rings, [{ ring: 'kit', name: "Kit's keeping", slack: false, state: 'tight till Michaelmas', face: null, who: 'Wat Fenner' }]);
assert.deepEqual(room.work, [{
  visit: 'wat_kit_renewal', threading: 'kit_keeping', title: "Kit's keeping", who: 'Wat Fenner', due: 'By Saturday 14 February',
  price: 'Takes 6 hours · costs 3 years', years: 3, workable: true,
}]);
assert.equal(room.years, '0 years spent');
assert.equal(room.marsh, false);

// The price shown is the API's own: the night's hours and the next keeping's years, never worked out on the page.
const [work] = before.night_work;
assert.ok(work !== undefined && work.years === before.costs.next_keeping_years && work.hours === before.hours_left);

// Tied: the work leaves the table, the years are paid, and the ring still hangs tight (renewed early, it changes nothing).
const done = backRoomFrom(after);
assert.deepEqual(done.work, []);
assert.equal(done.years, '3 years spent');
assert.deepEqual(done.rings, room.rings);
assert.equal(backRoomFrom({ ...after, costs: { ...after.costs, years_spent: 1 } }).years, '1 year spent');

// From its due day a ring sags and asks for renewing; a face is drawn only for someone with a portrait.
const [ring] = before.wall;
assert.ok(ring !== undefined);
const slack = ringFacts({ ...ring, is_due: true, asked_by: { ...ring.asked_by, portrait: 'kit' } });
assert.deepEqual([slack.slack, slack.state, slack.face], [true, 'slack · renew', 'kit']);

// The ledger note for a diagnosis owed a keeping says so; one owed nothing yet says nothing.
const notes = before.ledger.map(noteOf);
assert.deepEqual(notes.map((n) => [n.visit, n.owes]), [['bryony_gran_tired', null], ['wat_kit_renewal', 'Keeping owed']]);
