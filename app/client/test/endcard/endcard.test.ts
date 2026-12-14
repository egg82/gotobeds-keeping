// The end of play, from the API's fields: the ending's card laid on the room with its name and line, and a line in
// Ebba's hand drawn in her face with no portrait, keyed on the line's `hand` field, never on who speaks.
import assert from 'node:assert/strict';
import type { LineView } from '../../src/api';
import { endCardEl } from '../../src/counter/room/endcard';
import { drawSlip } from '../../src/counter/talk/slip';
import { personOf } from '../../src/counter/talk/talk';
import { asDoc, asFake, FakeDocument } from '../dom';

const line = (id: string, text: string, hand: 'ebba' | null, speaker: LineView['speaker']): LineView =>
  ({ id, speaker, mood: 'neutral', spans: [{ text, cue: null, points_at: [] }], figures: [], hand });
const ebba = { kind: 'villager' as const, id: 'ebba', name: 'Ebba' };
const shop = { kind: 'shop' as const, id: null, name: null };

const card = asFake(endCardEl(asDoc(new FakeDocument()), { title: 'Nine nights',
  line: line('card_nine_nights', 'Bryony walked out nine nights running.', null, shop) }));
assert.equal(card.text, 'Nine nightsBryony walked out nine nights running.');
assert.ok(card.className.includes('end-card'));

const people = [{ id: 'ebba', name: 'Ebba', called: 'Ebba', portrait: null }];
const said = line('nine_close_ebba', 'Put the kettle on.', 'ebba', ebba);
assert.equal(personOf({ line: said, people }), null, 'a line in her hand draws no face');
assert.equal(personOf({ line: { ...said, hand: null }, people })?.id, 'ebba', 'the same speaker without the field would');
const slip = asFake(drawSlip(asDoc(new FakeDocument()), { items: [{ line: said, people }] }, 0, () => {}, null));
const written = slip.kids.find((k) => typeof k !== 'string' && k.className.startsWith('line'));
assert.ok(written !== undefined && typeof written !== 'string' && written.className === 'line ebba');
