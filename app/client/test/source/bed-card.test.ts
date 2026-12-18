// The herb bed's card in its two weeks' states, from the server's `tended_this_week`: waiting, it lists what it brings;
// picked, it says so, lists nothing and never says "Not picked".
import assert from 'node:assert/strict';
import type { CommandResult, SourcingView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { card } from '../../src/counter/source/sheet';
import { asDoc, asFake, FakeDocument } from '../dom';
import teaAfternoon from '../make/fixtures/tea_afternoon.json';
import tendedBed from './fixtures/tended_bed.json';

const doc = asDoc(new FakeDocument());
const bedOf = (state: StateView): SourcingView => counterFrom(state).sourcing.find((s) => s.id === 'herb_bed')!;
const text = (view: SourcingView): string => asFake(card(doc, view, () => {})).text;

const waiting = text(bedOf(teaAfternoon as StateView));
assert.ok(waiting.includes('The bed grows once a week, on Monday.') && waiting.includes('Brings') && waiting.includes('Sage ×3'), waiting);
const picked = text(bedOf((tendedBed as CommandResult).state));
assert.ok(picked.includes('You picked the bed this week. It grows again on Monday.'), picked);
assert.ok(!picked.includes('Brings') && !picked.includes('Not picked') && !picked.includes('Sage'), picked);
