// The supplies sheet, from the API's captured answers: what each card says, and that what it showed is what
// the command did.
import assert from 'node:assert/strict';
import type { CommandResult, ScheduleView, StateView } from '../../src/api';
import { weekOf } from '../../src/counter/calendar';
import { counterFrom } from '../../src/counter/facts';
import { countText, hasSourcing, sheetOrder, sourceRowOf } from '../../src/counter/source/rows';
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
import pickingAfternoon from './fixtures/picking_afternoon.json';
import pickedRoute from './fixtures/picked_route.json';

// Tuesday afternoon, the bottles gone to Josiah as he went and a sleep tea made from the valerian still held: the herb bed and
// Josiah's two lots, all takeable.
const tuesday = counterFrom(cartAfternoon as StateView);
assert.deepEqual(tuesday.sourcing.map((s) => s.id), ['herb_bed', 'carter_order', 'cart_spirits']);
const [bed, cart] = tuesday.sourcing.map(sourceRowOf);
assert.deepEqual([bed!.when, bed!.cost, bed!.takeable], [null, { label: 'Takes', text: '2 h', say: 'Takes 2 hours' }, true]);
assert.deepEqual([cart!.when, cart!.cost, cart!.takeable], ['With the carter today', { label: 'Takes', text: '1 h', say: 'Takes 1 hour' }, true]);
assert.deepEqual(cart!.command, { kind: 'source', payload: { sourcing: 'carter_order' } });

// The order did what the card showed: its hours, and every holding's "after".
const ordered = (orderedCart as CommandResult).state;
const shown = tuesday.sourcing[1]!;
assert.equal(ordered.hours_left, tuesday.slot.hoursLeft - shown.hours);
const held = (id: string): number => ordered.stock.find((s) => s.id === id)?.count ?? 0;
for (const h of shown.holdings) assert.equal(held(h.id), h.held_after, h.id);
assert.equal(held('sleep_tea'), 0, 'the first wanted remedy held is the one taken');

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

// Wednesday 3 June, the first picking afternoon with three routes: each is a card brought by Bryony's picking, naming only the plants in season
// that day (willow bark and yarrow on the holt, coltsfoot, horehound and peppermint on the drove, sundew on the lode), not a lot and not the herb bed. The slip's prompt is the
// server's line, and once a route is walked the prompt goes and the server's line for it comes back with the command.
const picking = counterFrom(pickingAfternoon as StateView);
assert.deepEqual(picking.sourcing.map((s) => [s.id, s.route, s.lot]), [['herb_bed', false, false], ['route_holt', true, false], ['route_drove', true, false], ['route_lode', true, false]]);
const [holt, drove] = picking.sourcing.filter((s) => s.route);
assert.deepEqual(holt!.brings.map((b) => b.ingredient.id), ['willow_bark', 'yarrow']);
assert.deepEqual(drove!.brings.map((b) => b.ingredient.id), ['coltsfoot', 'horehound', 'peppermint']);
assert.deepEqual([sourceRowOf(holt!).when, sourceRowOf(holt!).cost.text, holt!.verb], ["In Bryony's basket today", '4 h', 'Choose']);
assert.equal(picking.routePrompt, 'Bryony has the basket over her arm. Ebba\'s routes are pencilled inside the drawer. Which one should she walk today?');
assert.equal(tuesday.routePrompt, null, 'a cart afternoon has no route to pick');
assert.deepEqual(sheetOrder(picking.sourcing).map((s) => s.id), ['route_holt', 'route_drove', 'route_lode', 'herb_bed'], 'the offered routes come first, then the herb bed');
assert.deepEqual(sheetOrder(tuesday.sourcing).map((s) => s.id), ['herb_bed', 'carter_order', 'cart_spirits'], 'every other day keeps the API order');
const walked = pickedRoute as CommandResult;
assert.equal(counterFrom(walked.state).routePrompt, null, 'nothing left to pick once a route is walked');
assert.equal(walked.said.map((l) => l.spans.map((s) => s.text).join('')).join(''),
  "Bryony takes the basket and goes. She's back before dusk.");
for (const h of holt!.holdings) assert.equal(walked.state.stock.find((s) => s.id === h.id)?.count ?? 0, h.held_after, h.id);
