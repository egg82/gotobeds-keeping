// What the front offers, decided from the api's real answers.
import assert from 'node:assert/strict';
import type { SaveInfo, SaveList } from '../../src/api';
import type { JoinPreview } from '../../src/front/calls';
import { hasRoom, lookFor, menuFor, slipOf } from '../../src/front/model';
import { DEVICE, DOWN_LINE, LIMIT_LINE, moves, tooMany } from '../../src/front/text';
import joinPreview from './fixtures/join_preview.json';
import joinPreviewSame from './fixtures/join_preview_same.json';
import savesEmpty from './fixtures/saves_empty.json';
import savesThree from './fixtures/saves_three.json';

const three = savesThree.body as SaveList;
const [first, second] = three.saves as [SaveInfo, SaveInfo, SaveInfo];

// A slip reads the in-game date, never a wall-clock time; a save a newer build wrote shows its number alone.
assert.deepEqual(slipOf(second), { number: 'No. 2', date: 'Tuesday 3 February', place: 'Carter', feast: null });
assert.deepEqual(slipOf(first), { number: 'No. 1', date: 'Monday 2 February', place: null, feast: 'Candlemas' });
const over = { ...first, summary: { ...first.summary!, village_names: [], ended: 'Everyone else is all right' } };
assert.deepEqual(slipOf(over), { number: 'No. 1', date: 'Monday 2 February', place: 'Everyone else is all right', feast: 'Candlemas' }, 'once play is over the slip names the ending');
assert.deepEqual(slipOf({ ...first, summary: null }), { number: 'No. 1', date: null, place: null, feast: null });

// The title: begin on a first visit, continue from the newest save after, a closed shop with its reason otherwise.
assert.deepEqual(menuFor({ ok: true, value: savesEmpty.body as SaveList }), { kind: 'begin' });
const menu = menuFor({ ok: true, value: three });
assert.equal(menu.kind, 'continue');
if (menu.kind === 'continue') {
  assert.equal(menu.count, 3);
  assert.equal(menu.newest.save_id, 3, 'the newest is the one whose log last grew, not the highest day');
}
assert.deepEqual(menuFor({ ok: false, why: 'limit' }), { kind: 'closed', line: LIMIT_LINE });
assert.deepEqual(menuFor({ ok: false, why: 'offline' }), { kind: 'closed', line: DOWN_LINE });
assert.deepEqual(menuFor({ ok: false, why: 'down' }), { kind: 'closed', line: DOWN_LINE });

// The shelf offers a new save only while it has room.
assert.equal(hasRoom(three), true);
assert.equal(hasRoom({ ...three, saves: [...three.saves, first] }), true, 'four of five');
assert.equal(hasRoom({ ...three, saves: [...three.saves, first, second] }), false, 'five of five');

// A preview line says what moves; over the cap it uses the browser's own count, since the refusal carries none.
const ready = lookFor({ ok: true, value: joinPreview.body as JoinPreview }, three, DEVICE.mine, DEVICE.badCode);
assert.deepEqual(ready, { kind: 'ready', line: "Your 1 save here joins that shop's 3." });
assert.equal(lookFor({ ok: true, value: joinPreviewSame.body as JoinPreview }, three, DEVICE.mine, DEVICE.badCode).kind, 'same');
assert.deepEqual(lookFor({ ok: false, why: 'over' }, three, DEVICE.mine, DEVICE.badCode),
  { kind: 'over', line: "Your 3 saves and that shop's would come to more than 5." });
assert.deepEqual(lookFor({ ok: false, why: 'bad-code' }, three, DEVICE.mine, DEVICE.badCode), { kind: 'refused', line: DEVICE.badCode });
assert.deepEqual(lookFor({ ok: false, why: 'limit' }, three, DEVICE.mine, DEVICE.badCode), { kind: 'refused', line: LIMIT_LINE });

assert.equal(moves(2, 3), "Your 2 saves here join that shop's 3.");
assert.equal(moves(0, 3), 'Join that shop and its 3 saves.');
assert.equal(moves(0, 1), 'Join that shop and its 1 save.');
assert.equal(moves(2, 0), 'Your 2 saves here move to that shop.');
assert.equal(tooMany(null, 5), 'Those saves would come to more than 5.');
