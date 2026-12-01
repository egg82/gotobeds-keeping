// The afternoon's supplies, from the API's captured answers: what each card says, and that what it showed is what
// the command did.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { countText, hasSourcing, sourceRowOf } from '../../src/counter/source/rows';
import bryonyState from '../counter/fixtures/bryony_state.json';
import eelAfternoon from '../make/fixtures/eel_afternoon.json';
import teaAfternoon from '../make/fixtures/tea_afternoon.json';
import cartAfternoon from './fixtures/cart_afternoon.json';
import orderedCart from './fixtures/ordered_cart.json';
import tendedBed from './fixtures/tended_bed.json';

// Tuesday afternoon with the bottles still held: the herb bed and Josiah's cart, both takeable.
const tuesday = counterFrom(cartAfternoon as StateView);
assert.deepEqual(tuesday.sourcing.map((s) => s.id), ['herb_bed', 'carter_order']);
const [bed, cart] = tuesday.sourcing.map(sourceRowOf);
assert.deepEqual([bed!.when, bed!.cost, bed!.takeable], [null, 'Takes 2 hours', true]);
assert.deepEqual([cart!.when, cart!.cost, cart!.takeable], ['With the carter today', 'Takes 1 hour', true]);
assert.deepEqual(cart!.command, { kind: 'source', payload: { sourcing: 'carter_order' } });

// The order did what the card showed: its hours, and every holding's "after".
const ordered = (orderedCart as CommandResult).state;
const shown = tuesday.sourcing[1]!;
assert.equal(ordered.hours_left, tuesday.slot.hoursLeft - shown.hours);
const held = (id: string): number => ordered.stock.find((s) => s.id === id)?.count ?? 0;
for (const h of shown.holdings) assert.equal(held(h.id), h.held_after, h.id);
assert.equal(held('bottled_stock'), 0, 'the first wanted remedy held is the one taken');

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

// The morning has no supplies: the counter object stays inert.
assert.equal(hasSourcing(counterFrom(bryonyState as StateView).sourcing), false);
assert.deepEqual([countText(1), countText(2)], ['', ' ×2']);
