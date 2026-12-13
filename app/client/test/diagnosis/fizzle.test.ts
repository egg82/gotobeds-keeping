// A commit the grimoire refuses (a fizzle) says why without giving the answer: the picked remedy isn't for the picked
// condition, both named from the table (#1100). The line stays until the plan changes, and Settle on it stays live.
import assert from 'node:assert/strict';
import type { CaseView, Outcome, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { DiagnosisState } from '../../src/diagnosis/state';
import { StateStack } from '../../src/shell/stack';
import { FakeDocument, FakeElement, asDom, serve, settle, stubObserver, tap } from '../dom';
import bryonyState from '../counter/fixtures/bryony_state.json';
import served from './fixtures/case_bryony.json';
import fizzled from './fixtures/serve_fizzled.json';

stubObserver();
const table = served as CaseView;
const visit = counterFrom(bryonyState as StateView).visit!;

const doc = new FakeDocument();
const root = new FakeElement('main', doc);
const stack = new StateStack(asDom(root));
const done: (Outcome | null)[] = [];
const server = serve({ status: 422, body: fizzled });
stack.push(new DiagnosisState(stack, { saveId: 7, commands: 3, visit, table, script: null }, (o) => done.push(o)));
const layer = root.kids[0] as FakeElement;
const fizzle = (): string | undefined => layer.querySelector<FakeElement>('.fizzled')?.text;

tap(layer, '[data-key="condition:gran_tired"]');
tap(layer, '[data-key="remedy:sleep_tea"]');
assert.equal(fizzle(), undefined, 'nothing is said before a commit');
tap(layer, '[data-key="commit"]');
await settle();
server.restore();
assert.equal(fizzle(), "Sleep tea isn't for Gran's worn out.");
assert.equal(layer.querySelector<FakeElement>('.fizzled')?.attrs['role'], 'status');
assert.match(layer.querySelector<FakeElement>('[data-key="commit"]')?.className ?? '', /refused/, 'the commit still shakes');
assert.equal(layer.querySelector<FakeElement>('[data-key="commit"]')?.tag, 'button', 'Settle on it is not greyed');
assert.deepEqual(done, [], 'the surface stays open for another try');

tap(layer, '[data-key="remedy:tonic"]');
assert.equal(fizzle(), undefined, 'gone once the plan changes');
