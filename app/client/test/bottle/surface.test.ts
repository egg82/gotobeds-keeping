// The back room's slip for a calling back, from answers captured off the real API over the shipped content
// (fixtures/capture.py): the night Wat's First bottle is owed, and the state after it.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { figure } from '../../src/counter/figure';
import nightJson from './fixtures/call_night.json';
import calledJson from './fixtures/called.json';

const night = nightJson as StateView;
const called = calledJson as CommandResult;

// The slip says the night and the years, from the API's preview, and the seal step names the price again. Its words are the
// shipped case's, read from the night's listing.
const [slip] = backRoomFrom(night).callings;
const [work] = night.call_work;
assert.ok(slip !== undefined && work !== undefined);
assert.deepEqual([slip.kind, slip.visit, slip.calling, slip.title, slip.who, slip.workable],
  ['call', work.visit, work.calling, work.name, work.villager.name, work.workable]);
assert.deepEqual(slip.price.slice(0, 2), [figure(`${work.hours} h`, `Takes ${work.hours} hours`, 'Takes'), figure(`−${work.years} years`, `Costs ${work.years} years`)]);
assert.deepEqual(slip.years, figure(`−${work.years} years`, `Sealing it costs ${work.years} years`, 'Sealing'));
assert.deepEqual(backRoomFrom(called.state).callings, [], 'called: the slip leaves the table');
assert.equal(called.state.costs.years_spent, night.costs.years_spent + work.years);
assert.deepEqual(called.state.wall.filter((r) => r.ring === work.ring).map((r) => r.due), [null], 'the ring hangs with no due date');
