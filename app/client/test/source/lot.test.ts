// A cart lot's card names the hours its Buy costs, from the server's own field: a lot the server says takes 3 h says "Takes 3 h".
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { lotCard } from '../../src/counter/source/lot';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';
import cartAfternoon from './fixtures/cart_afternoon.json';

const lot = counterFrom(cartAfternoon as StateView).sourcing.find((s) => s.lot)!;
const doc = asDoc(new FakeDocument());
for (const hours of [1, 3]) {
  const card = asFake(lotCard(doc, { ...lot, hours }, () => {}));
  const cost = card.querySelector<FakeElement>('.cost');
  assert.ok(cost !== null, 'the card has its hours figure');
  assert.equal(cost.attrs['aria-label'], `Takes ${hours} ${hours === 1 ? 'hour' : 'hours'}`);
  assert.equal(cost.text, `Takes ${hours} h`);
}
