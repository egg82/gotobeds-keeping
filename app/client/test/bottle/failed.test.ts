// A server error on a commit is not a refusal: the rules' 422 shakes the control, and a 5xx says the shop could not take
// the seal, so the player does not read a crash as the working failing (#1018). Unreachable stays the calm closed state.
import assert from 'node:assert/strict';
import type { BottleView } from '../../src/api';
import { postCommand } from '../../src/api';
import { BottleState } from '../../src/bottle/state';
import { figure } from '../../src/counter/figure';
import { DOWN_LINE, settle } from '../../src/counter/talk/play';
import { StateStack } from '../../src/shell/stack';
import { FakeDocument, FakeElement, asDom, serve, stubObserver } from '../dom';
import bottleJson from './fixtures/first.json';

const status = (code: number): typeof fetch => async () => new Response('{}', { status: code });
assert.deepEqual(await postCommand(7, 0, 'call_back', {}, status(500)), { kind: 'failed' });
assert.deepEqual(await postCommand(7, 0, 'call_back', {}, status(503)), { kind: 'failed' });
assert.deepEqual(await postCommand(7, 0, 'call_back', {}, async () => { throw new TypeError('offline'); }), { kind: 'down' });
const step = await settle({ saveId: 7, commands: 0 } as never, { kind: 'failed' });
assert.equal(step.kind, 'held');
assert.ok(step.kind === 'held' && step.message !== null && step.message !== DOWN_LINE, 'a crash is not the calm closed state');

stubObserver();
const doc = new FakeDocument();
const root = new FakeElement('main', doc);
const stack = new StateStack(asDom(root));
const done: unknown[] = [];
const base = { visit: 'v', title: 't', who: 'w', due: '', price: [], sidePrice: null };
stack.push(new BottleState(stack, { saveId: 7, commands: 3, table: { ...(bottleJson as BottleView), guide: [] },
  job: { ...base, calling: (bottleJson as BottleView).id, years: figure('−3 years', 'Costs 3 years', 'Sealing'), held: {}, first: false } },
  (o) => done.push(o)));
const layer = root.kids[0] as FakeElement;
const server = serve({ status: 500 });
for (const piece of ['item-water', 'item-honey']) layer.querySelector<FakeElement>(`[data-key="${piece}"]`)!.click();
layer.querySelector<FakeElement>('[data-key="seal"]')!.click();
await new Promise((r) => setTimeout(r, 0));
server.restore();
assert.equal(server.posted.length, 1, 'the seal was sent');
const notice = layer.querySelector<FakeElement>('.notice');
assert.ok(notice !== null && notice.text !== '' && notice.text !== DOWN_LINE, 'the page says the seal did not go through');
assert.equal(layer.querySelector<FakeElement>('[data-key="seal"]')!.className.includes('refused'), false, 'it is not drawn as a refusal');
assert.deepEqual(done, [], 'the room is handed nothing: the plan stays for another try');
