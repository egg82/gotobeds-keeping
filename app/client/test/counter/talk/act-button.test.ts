// The card before an ending's act names it on the slip's advance: the same button, the same place, the same advance.
import assert from 'node:assert/strict';
import type { LineView } from '../../../src/api';
import { drawSlip } from '../../../src/counter/talk/slip';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../../dom';

const shop = { kind: 'shop' as const, id: null, name: null };
const line = (id: string, act?: string): LineView =>
  ({ id, speaker: shop, mood: 'neutral', spans: [{ text: id, cue: null, points_at: [] }], figures: [], ...(act === undefined ? {} : { act }) });
const talk = { items: ['card', 'act', 'after'].map((id) => ({ line: line(id, id === 'act' ? 'Seal the bottle' : undefined), people: [] })) };

function advance(index: number): { button: FakeElement | undefined; taps: number[] } {
  const taps: number[] = [];
  const slip = asFake(drawSlip(asDoc(new FakeDocument()), talk, index, () => taps.push(index), null));
  const button = slip.all().find((e: FakeElement) => e.dataset['action'] === 'go_on');
  button?.click();
  return { button, taps };
}

const before = advance(0);
assert.equal(before.button?.text, 'Seal the bottle', 'the card before the act names it');
assert.equal(before.button?.parent?.dataset['region'], 'foot', 'in the foot, where "Go on" sits');
assert.deepEqual(before.taps, [0], 'and advances as "Go on" does');
assert.equal(advance(1).button?.text, 'Go on', 'the act card itself reads on with "Go on"');
assert.equal(advance(1).button?.dataset['fill'], undefined);
