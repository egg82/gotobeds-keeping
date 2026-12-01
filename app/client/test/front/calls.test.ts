// The front's calls against the api's real answers (fixtures captured from the running api).
import assert from 'node:assert/strict';
import { begin, hasAccount, join, makeCode, preview, remove, saves } from '../../src/front/calls';
import codeLimited from './fixtures/code_limited.json';
import deleteDone from './fixtures/delete_done.json';
import deleteGone from './fixtures/delete_gone.json';
import joinBad from './fixtures/join_bad_code.json';
import joinDone from './fixtures/join_done.json';
import joinLimited from './fixtures/join_limited.json';
import joinOver from './fixtures/join_over_cap.json';
import joinPreview from './fixtures/join_preview.json';
import joinPreviewSame from './fixtures/join_preview_same.json';
import joinRefused from './fixtures/join_refused.json';
import joinUsed from './fixtures/join_used.json';
import meAccount from './fixtures/me_account.json';
import meNone from './fixtures/me_none.json';
import saveMade from './fixtures/save_made.json';
import savesThree from './fixtures/saves_three.json';
import transferCode from './fixtures/transfer_code.json';
import { offline, serving } from './replay';

const listed = await saves(serving({ 'GET /api/saves': savesThree }));
assert.ok(listed.ok);
if (listed.ok) assert.deepEqual(listed.value.saves.map((s) => s.number), [1, 2, 3]);

const made = await begin(serving({ 'POST /api/saves': saveMade }));
assert.ok(made.ok);

// A delete answers 204 with no body: that is a success, not an unreadable answer.
assert.deepEqual(await remove(3, serving({ 'DELETE /api/saves/3': deleteDone })), { ok: true, value: undefined });
assert.deepEqual(await remove(3, serving({ 'DELETE /api/saves/3': deleteGone })), { ok: false, why: 'gone' });

assert.deepEqual(await hasAccount(serving({ 'GET /api/me': meNone })), { ok: true, value: false });
assert.deepEqual(await hasAccount(serving({ 'GET /api/me': meAccount })), { ok: true, value: true });

const code = await makeCode(serving({ 'POST /api/transfer-code': transferCode }));
assert.ok(code.ok);
if (code.ok) assert.match(code.value.code, /^[A-Z2-9]{4}-[A-Z2-9]{4}$/);
assert.deepEqual(await makeCode(serving({ 'POST /api/transfer-code': codeLimited })), { ok: false, why: 'limit' });

const seen = await preview('ABCD-EFGH', serving({ 'POST /api/join-preview': joinPreview }));
assert.ok(seen.ok);
if (seen.ok) assert.equal(seen.value.same_account, false);
const same = await preview('ABCD-EFGH', serving({ 'POST /api/join-preview': joinPreviewSame }));
assert.ok(same.ok && same.value.same_account);
assert.deepEqual(await preview('AAAA-AAAA', serving({ 'POST /api/join-preview': joinBad })), { ok: false, why: 'bad-code' });
assert.deepEqual(await preview('ABCD-EFGH', serving({ 'POST /api/join-preview': joinOver })), { ok: false, why: 'over' });
assert.deepEqual(await preview('ABCD-EFGH', serving({ 'POST /api/join-preview': joinLimited })), { ok: false, why: 'limit' });

assert.deepEqual(await join('ABCD-EFGH', serving({ 'POST /api/join': joinDone })), { ok: true, value: { moved: 1 } });
assert.deepEqual(await join('ABCD-EFGH', serving({ 'POST /api/join': joinUsed })), { ok: false, why: 'bad-code' });
assert.deepEqual(await join('ABCD-EFGH', serving({ 'POST /api/join': joinRefused })), { ok: false, why: 'over' });

for (const call of [saves(offline), begin(offline), remove(1, offline), hasAccount(offline), makeCode(offline), preview('x', offline), join('x', offline)]) {
  assert.deepEqual(await call, { ok: false, why: 'offline' }, 'an unreachable api is its own reason');
}
