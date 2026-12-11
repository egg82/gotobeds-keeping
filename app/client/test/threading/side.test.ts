// A keeping that may win with a side effect, said before the tie-off: the cottage's case as the API serves it (its table
// in readings.json, generated from the shipped case by tests/minigames/ring/test_client_readings.py), its status line for
// a ring that holds Gran's latch too and one that leaves it, and the price at a year more. The side price is written here over Wat's captured night work, since no captured night owes the
// cottage; its figures are the server's (tests/back_room_contract/test_side_price.py holds them to what tying it off pays).
import assert from 'node:assert/strict';
import type { CostsView, NightWorkView, StateView, ThreadingView } from '../../src/api';
import { sidePriceOf } from '../../src/backroom/price';
import { readingOf, withSide, type Ring } from '../../src/threading/reading';
import { statusOf } from '../../src/threading/words';
import { said, shown } from '../figures';
import generated from './fixtures/readings.json';
import kitJson from './fixtures/kit_keeping.json';
import night from '../backroom/fixtures/night_at_wat.json';

const cottage = (generated as { table: ThreadingView }[]).find((c) => c.table.id === 'cottage_keeping')!.table;
const kit = kitJson as ThreadingView;
assert.equal(cottage.side, 'latch');
assert.equal(kit.side, null);

const sideRing: Ring = ['grass', 'key', 'nail', 'latch_string'];
const cleanRing: Ring = ['feather', 'latch_string', 'key', 'nail'];
assert.equal(withSide(cottage, readingOf(cottage, sideRing)), true);
assert.equal(withSide(cottage, readingOf(cottage, cleanRing)), false);
assert.equal(statusOf(cottage, sideRing, readingOf(cottage, sideRing), true), 'The cottage held fast. The ring holds Gran\'s latch too.');
assert.equal(statusOf(cottage, cleanRing, readingOf(cottage, cleanRing), true), 'The cottage held fast. The ring leaves Gran\'s latch alone.');
// A ring that does not hold the goal says nothing of the latch: it would not tie off.
const bare: Ring = [null, null, null, null];
assert.equal(statusOf(cottage, bare, readingOf(cottage, bare), true), 'The cottage not held');
assert.equal(statusOf(cottage, bare, readingOf(cottage, bare), false), null, 'nothing is read from an unguided ring with an empty place');

const state = night as StateView;
const [work] = state.night_work as [NightWorkView];
const costs: CostsView = state.costs;
assert.equal(work.side, null);
assert.equal(sidePriceOf(work, costs), null, 'a threading with no side effect has no side price');
const side = { years: work.years + 1, takes_last_years: false, years_after_next: costs.years_after_next + 1, room_after_next: null };
const price = sidePriceOf({ ...work, side }, costs)?.('Gran\'s latch') ?? [];
assert.equal(shown(price), 'Takes 6 h · −4 years · Holding Gran\'s latch too costs a year more. · '
  + 'Holds till Tuesday 29 September · The church door\'s water mark will stay still on Saturday 14 February · Years spent 0 → 4');
assert.equal(said(price), 'Takes 6 hours. Costs 4 years. Holding Gran\'s latch too costs a year more.. '
  + 'Holds till Tuesday 29 September. The church door\'s water mark will stay still on Saturday 14 February. Years spent: 0, then 4');
const last = sidePriceOf({ ...work, side: { ...side, takes_last_years: true } }, { ...costs, takes_last_years: false })?.('Gran\'s latch') ?? [];
assert.ok(shown(last).endsWith('This working takes your last years. At dawn you walk into the marsh.'), 'the side price says when it takes the last years');
