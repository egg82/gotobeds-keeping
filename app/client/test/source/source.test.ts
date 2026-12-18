// The supplies sheet, from the API's captured answers: what each card says, and that what it showed is what
// the command did.
import assert from 'node:assert/strict';
import type { CommandResult, ScheduleView, StateView } from '../../src/api';
import { weekOf } from '../../src/counter/calendar';
import { counterFrom } from '../../src/counter/facts';
import { clippedText, countText, hasSourcing, sourceRowOf } from '../../src/counter/source/rows';
import bryonyState from '../counter/fixtures/bryony_state.json';
import eelAfternoon from '../make/fixtures/eel_afternoon.json';
import teaAfternoon from '../make/fixtures/tea_afternoon.json';
import cartAfternoon from './fixtures/cart_afternoon.json';
import orderedCart from './fixtures/ordered_cart.json';
import tendedBed from './fixtures/tended_bed.json';
import askedBryony from './fixtures/asked_bryony.json';
import askedSchedule from './fixtures/asked_bryony_schedule.json';
import bryonyAtCounter from './fixtures/bryony_at_counter.json';
import sundewArrived from './fixtures/sundew_arrived.json';

// Tuesday afternoon, the bottles gone to Josiah as he went and a sleep tea made from the valerian still held: the herb bed and
// Josiah's two lots: the bed takeable, and the bed's and the carter's lots held back because the one remedy they would take is
// the sleep tea Bryony waits on, so a payment must be named.
const tuesday = counterFrom(cartAfternoon as StateView);
assert.deepEqual(tuesday.sourcing.map((s) => s.id), ['herb_bed', 'carter_order', 'cart_spirits']);
const [bed, cart] = tuesday.sourcing.map(sourceRowOf);
assert.deepEqual([bed!.when, bed!.cost, bed!.takeable], ['The bed grows once a week, on Monday.', { label: 'Takes', text: '2 h', say: 'Takes 2 hours' }, true]);
assert.deepEqual([cart!.when, cart!.cost, cart!.takeable], ['With the carter today', { label: 'Takes', text: '1 h', say: 'Takes 1 hour' }, false]);
assert.deepEqual(cart!.command, { kind: 'source', payload: { sourcing: 'carter_order' } });

// The order did what the card showed: its hours, and every holding's "after".
const ordered = (orderedCart as CommandResult).state;
const shown = tuesday.sourcing[1]!;
assert.equal(ordered.hours_left, tuesday.slot.hoursLeft - shown.hours);
const held = (id: string): number => ordered.stock.find((s) => s.id === id)?.count ?? 0;
assert.equal(shown.held_back, true);
assert.equal(held('sleep_tea'), 0, 'the payment named is the one taken');
assert.equal(held('salt'), 2);

// The lots are cards with what each takes and how many the shop holds; the herb bed is not a lot. Buying one marks that lot
// bought and no other, and the week strip names the cart's goods on its days.
assert.deepEqual(tuesday.sourcing.map((s) => s.lot), [false, true, true]);
assert.deepEqual(tuesday.sourcing[0]!.pays, []);
assert.deepEqual(tuesday.sourcing[1]!.pays.map((p) => [p.id, p.said, p.held]),
  [['bottled_stock', 'bottle', 0], ['sleep_tea', 'sleep tea', 1], ['salted_eel', 'salted eel', 0], ['sage', 'sage', 0], ['bog_myrtle', 'bog myrtle', 0]]);
assert.deepEqual(tuesday.sourcing.map((s) => s.bought), [false, false, false]);
assert.deepEqual(counterFrom(ordered).sourcing.map((s) => s.bought), [false, true, false]);
assert.equal(ordered.week_cart, "Josiah's cart today: salt, spirits.");

// After trading the bottles to Josiah at the counter, the cart is listed but refused: nothing left to pay with.
const traded = counterFrom(eelAfternoon as StateView);
const refused = traded.sourcing.find((s) => s.id === 'carter_order')!;
assert.equal(refused.takeable, false);
assert.ok(refused.holdings.every((h) => h.held_now === h.held_after), 'a refused card shows nothing moving');
assert.equal(hasSourcing(traded.sourcing), true);

// Tending the herb bed on day one's afternoon brings each of its plants, as shown.
const monday = counterFrom(teaAfternoon as StateView);
const tend = monday.sourcing.find((s) => s.id === 'herb_bed')!;
const tended = (tendedBed as CommandResult).state;
for (const h of tend.holdings) assert.equal(tended.stock.find((s) => s.id === h.id)?.count ?? 0, h.held_after, h.id);

// The bed's card says where its week stands, from the server's field: waiting before the tending, picked after it.
const picked = tended.sourcing.find((s) => s.id === 'herb_bed')!;
assert.deepEqual([tend.tended_this_week, picked.tended_this_week], [false, true]);
assert.equal(sourceRowOf(tend).when, 'The bed grows once a week, on Monday.');
assert.equal(sourceRowOf(picked).when, 'You picked the bed this week. It grows again on Monday.');

// The bed's cap, per plant: the one valerian already held leaves one in the bed; with nothing cut there is no line; each
// plant cut gets a line saying how many of it the shelf holds and how many are not picked.
assert.equal(tend.cap, 3);
assert.deepEqual(tend.brings.map((b) => [b.count, b.clipped]), [[2, 1], [3, 0], [3, 0], [3, 0], [3, 0]]);
assert.deepEqual(clippedText(tend), ['The shelf holds 3 valerian at most, so 1 isn\'t picked.']);
const cut = (counts: number[]) => ({ ...tend, brings: tend.brings.map((b, i) => ({ ...b, count: 1, clipped: counts[i]! })) });
assert.deepEqual(tend.brings.map((b) => b.ingredient.id), ['valerian', 'sage', 'comfrey', 'bog_myrtle', 'angelica']);
assert.deepEqual(clippedText(cut([0, 0, 0, 0, 0])), []);
assert.deepEqual(clippedText(cut([0, 1, 0, 0, 0])), ['The shelf holds 3 sage at most, so 1 isn\'t picked.']);
assert.deepEqual(clippedText(cut([0, 0, 0, 2, 0])), ['The shelf holds 3 bog myrtle at most, so 2 aren\'t picked.']);
assert.deepEqual(clippedText(cut([0, 1, 0, 2, 0])), ['The shelf holds 3 sage at most, so 1 isn\'t picked.',
  'The shelf holds 3 bog myrtle at most, so 2 aren\'t picked.']);
assert.deepEqual(clippedText({ ...cut([0, 1, 0, 0, 0]), cap: 4 }), ['The shelf holds 4 sage at most, so 1 isn\'t picked.']);
assert.deepEqual(clippedText({ ...cut([0, 1, 0, 0, 0]), cap: null }), []);

// Day one's morning, Bryony's guided visit at the counter: nothing to ask her for until her next ordinary visit.
const dayOne = counterFrom(bryonyState as StateView).sourcing;
assert.deepEqual(dayOne, []);
assert.equal(hasSourcing(dayOne), false);

// Day four, a tea held: asking her says when her basket comes, takes the tea now and brings nothing yet.
const ask = counterFrom(bryonyAtCounter as StateView).sourcing.find((s) => s.id === 'bryony_sundew')!;
assert.deepEqual([sourceRowOf(ask).when, sourceRowOf(ask).cost, ask.takeable],
  ['In Bryony\'s basket on Saturday 7 February', { label: 'Takes', text: '1 h', say: 'Takes 1 hour' }, true]);
assert.deepEqual(ask.holdings.map((h) => h.id), ['sleep_tea', 'valerian'], 'nothing brought later is shown moving now');
assert.deepEqual(ask.holdings.map((h) => h.held_now - h.held_after), [1, 0], 'the tea is taken, the valerian kept');
const asked = (askedBryony as CommandResult).state;
const heldIn = (st: StateView, id: string): number => st.stock.find((s) => s.id === id)?.count ?? 0;
for (const h of ask.holdings) assert.equal(heldIn(asked, h.id), h.held_after, h.id);
assert.equal(heldIn(asked, 'sundew'), heldIn(bryonyAtCounter as StateView, 'sundew'));

// The calendar shows the basket on the day the card named, and it comes that dawn.
const square = weekOf(counterFrom(asked), [], askedSchedule as ScheduleView).find((s) => s.number === ask.arrives!.day)!;
assert.deepEqual(square.goods.map((g) => g.text), ['Bryony\'s basket: sundew']);
assert.equal(heldIn(sundewArrived as StateView, 'sundew'), heldIn(asked, 'sundew') + 1);
assert.deepEqual([countText(1), countText(2)], ['', ' ×2']);
