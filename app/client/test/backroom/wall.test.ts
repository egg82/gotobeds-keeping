// The wall as the player meets it: a slack ring's "Renew" is one tap that hands the room the ring to renew, with its
// price on the control; while the rules refuse it the control is inert, and a tight ring offers nothing.
import assert from 'node:assert/strict';
import type { RenewFacts, RingFacts } from '../../src/backroom/facts';
import { drawWall } from '../../src/backroom/wall';
import { figure } from '../../src/counter/figure';
import { FakeDocument, FakeElement, asDoc, asFake, tap } from '../dom';

const renew: RenewFacts = { ring: 'kit', title: "Kit's keeping", who: 'Wat Fenner', due: 'Gives way after Friday 2 October',
  price: [figure('6 h', 'Takes 6 hours', 'Takes'), figure('−3 years', 'Costs 3 years')], workable: true };
const slack: RingFacts = { ring: 'kit', name: "Kit's keeping", slack: true, state: 'slack till Friday 2 October', face: null,
  who: 'Wat Fenner', renew };

function wall(rings: RingFacts[]): { layer: FakeElement; taps: RenewFacts[] } {
  const taps: RenewFacts[] = [];
  return { layer: asFake(drawWall(asDoc(new FakeDocument()), rings, (r) => taps.push(r))), taps };
}

{
  const { layer, taps } = wall([slack]);
  const button = tap(layer, '.renew');
  assert.deepEqual(taps, [renew], 'one tap renews: no surface opens first');
  assert.match(button.text, /Takes 6 h.*−3 years/, 'the night and the years are on the control');
  assert.equal(button.attrs['aria-label'], "Renew Kit's keeping: Takes 6 hours. Costs 3 years. Gives way after Friday 2 October.");
}

{
  const { layer, taps } = wall([{ ...slack, renew: { ...renew, workable: false } }]);
  const button = tap(layer, '.renew');
  assert.deepEqual(taps, [], 'refused by the rules, the control is inert');
  assert.match(button.text, /−3 years/, 'and still says what it would cost');
}

{
  const { layer } = wall([{ ...slack, slack: false, state: 'tight till Michaelmas', renew: null }]);
  assert.equal(layer.querySelector('.renew'), null, 'a tight ring offers no renewal');
}
