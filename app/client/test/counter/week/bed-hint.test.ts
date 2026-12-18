// The shortage line's herb-bed source follows the server's `tended_this_week`: "afternoons" while the bed has this week's growth
// waiting, "from Monday" once it was picked; several bed plants joined keep one source part; no other kind reads the field.
import assert from 'node:assert/strict';
import type { NeedView, SourceView } from '../../../src/api';
import { needsLines } from '../../../src/counter/needs';

const bed = (tended: boolean | null): SourceView => ({ kind: 'herb_bed', name: null, who: null, slot: 'afternoon', weekdays: [], tended_this_week: tended });
const carter: SourceView = { kind: 'event', name: 'The carter', who: null, slot: 'afternoon', weekdays: ['tuesday', 'friday'], tended_this_week: true };
const need = (name: string, sources: SourceView[], short = 1): NeedView => ({ ingredient: { id: name, name, icon: null }, count: short, short, sources });

assert.deepEqual(needsLines([need('Sage', [bed(false)])]), ["Needs sage · Ebba's herb bed, afternoons"]);
assert.deepEqual(needsLines([need('Sage', [bed(true)])]), ["Needs sage · Ebba's herb bed, from Monday"]);
assert.deepEqual(needsLines([need('Sage', [bed(true)]), need('Comfrey', [bed(true)])]), ["Needs sage and comfrey · Ebba's herb bed, from Monday"]);
assert.deepEqual(needsLines([need('Sage', [bed(false)]), need('Comfrey', [bed(false)])]), ["Needs sage and comfrey · Ebba's herb bed, afternoons"]);
assert.deepEqual(needsLines([need('Spirits', [carter])]), ['Needs spirits · The carter, Tuesday and Friday afternoons']);
