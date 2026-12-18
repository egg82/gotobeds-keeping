// The wall as the player meets it: a slack ring's "Renew" hands the room the ring to open, with its price on the
// control; while the rules refuse it the control is inert, and a tight ring offers nothing.
import assert from 'node:assert/strict';
import type { RenewFacts, RingFacts } from '../../src/backroom/facts';
import { drawWall } from '../../src/backroom/wall';
import { figure } from '../../src/counter/figure';
import { FakeDocument, FakeElement, asDoc, asFake, tap } from '../dom';

const renew: RenewFacts = { ring: 'kit', title: "Kit's keeping", who: 'Wat Fenner', due: 'Gives way after Friday 2 October',
  price: [figure('6 h', 'Takes 6 hours', 'Takes'), figure('−3 years', 'Costs 3 years')], workable: true, refused: null,
  line: "You'll tie the same knots again, in the same places.", givesWay: 'If it gives way, Kit starts growing again.', night: false };
const slack: RingFacts = { ring: 'kit', name: "Kit's keeping", slack: true, state: 'slack till Friday 2 October', face: null,
  who: 'Wat Fenner', renew };

function wall(rings: RingFacts[]): { layer: FakeElement; taps: RenewFacts[]; slips: (string | null)[] } {
  const taps: RenewFacts[] = [];
  const slips: (string | null)[] = [];
  return { layer: asFake(drawWall(asDoc(new FakeDocument()), rings, (r) => taps.push(r), (r) => slips.push(r))), taps, slips };
}

{
  const { layer, taps } = wall([slack]);
  const button = tap(layer, '.renew');
  assert.deepEqual(taps, [renew], 'one tap opens the ring\'s screen: nothing is paid here');
  assert.match(button.text, /Takes 6 h.*−3 years/, 'the night and the years are on the control');
  assert.equal(button.attrs['aria-label'], "Renew: Kit's keeping. Takes 6 h · −3 years. Takes 6 hours. Costs 3 years. Gives way after Friday 2 October.");
  assert.match(button.text, /^Renew: Kit's keeping/, 'it names the ring it renews');
}

{
  const { layer, taps } = wall([{ ...slack, renew: { ...renew, workable: false } }]);
  const button = tap(layer, '.renew');
  assert.deepEqual(taps, [], 'refused by the rules, the control is inert');
  assert.match(button.text, /−3 years/, 'and still says what it would cost');
}

// A greyed Renew says why, keyed on the server's refusal code; a code with no line shows none, and a live one never does.
for (const [refused, line] of [['not_night', 'Rings are tied again at night.'],
  ['not_enough_hours', 'Not enough of the night is left to tie it again.'], ['slot_closed', 'Nothing more can be done tonight.'],
  ['no_renewal', null]] as const) {
  const { layer } = wall([{ ...slack, renew: { ...renew, workable: false, refused } }]);
  assert.equal(layer.querySelector<FakeElement>('.why')?.text ?? null, line, refused);
}
assert.equal(wall([slack]).layer.querySelector('.why'), null, 'a live Renew has no line');

{
  const { layer } = wall([{ ...slack, slack: false, state: 'tight till Michaelmas', renew: null }]);
  assert.equal(layer.querySelector('.renew'), null, 'a tight ring offers no renewal');
}

// With several slack rings the wall has one Renew, for the ring last chosen (the first until another is tapped), and it
// names that ring as the ring's own name field writes it.
{
  const rings = ['kit', 'wat', 'sedge'].map((id) => ({ ...slack, ring: id, name: `The ${id} keeping`, renew: { ...renew, ring: id } }));
  const { layer, taps } = wall(rings);
  assert.equal(layer.querySelectorAll('.renew').length, 1, 'the cost is drawn once, not once a ring');
  assert.match(tap(layer, '.renew').text, /^Renew: The kit keeping/, 'the bar names the first ring');
  layer.querySelectorAll<FakeElement>('.pick')[2]?.click();
  const chosen = tap(layer, '.renew');
  assert.match(chosen.text, /^Renew: The sedge keeping/, 'the name follows the chosen ring');
  assert.match(chosen.attrs['aria-label'] ?? '', /^Renew: The sedge keeping\./, 'and so does its accessible name');
  assert.deepEqual(taps.map((r) => r.ring), ['kit', 'sedge'], 'the chosen ring is the one renewed');
  assert.equal(layer.querySelectorAll('.renew').length, 1, 'and still drawn once');
}

// A ring the night's work lists is renewed from its night slip: the bar offers it no Renew, and chooses the first ring the
// night's work does not list.
{
  const listed = { ...slack, ring: 'sedge', name: 'The sedge keeping', renew: { ...renew, ring: 'sedge', night: true } };
  assert.equal(wall([listed]).layer.querySelector('.renew'), null, 'its one Renew is the slip');
  const { layer } = wall([listed, slack]);
  assert.match(tap(layer, '.renew').text, /^Renew: Kit's keeping/, 'the bar names the ring the night list leaves out');
}

// Every slack ring's art and words are a control, even when it is the only one; tapping a ring the night's work lists
// chooses its night slip, and the bar stays empty until a ring it renews is tapped.
{
  assert.equal(wall([slack]).layer.querySelectorAll('.pick').length, 1, 'a lone slack ring is tappable too');
  assert.equal(wall([{ ...slack, slack: false, renew: null }]).layer.querySelectorAll('.pick').length, 0, 'a tight ring is not');
  const listed = { ...slack, ring: 'sedge', name: 'The sedge keeping', renew: { ...renew, ring: 'sedge', night: true } };
  const { layer, slips } = wall([slack, listed]);
  const [kitPick, sedgePick] = layer.querySelectorAll<FakeElement>('.pick');
  sedgePick?.click();
  assert.equal(layer.querySelector('.renew'), null, 'the listed ring has no Renew on the bar');
  assert.equal(slips.at(-1), 'sedge', 'its tap chooses its night slip');
  kitPick?.click();
  assert.match(tap(layer, '.renew').text, /^Renew: Kit's keeping/, 'the other ring brings the bar\'s Renew back');
  assert.equal(slips.at(-1), null, 'and no slip stays chosen');
}
