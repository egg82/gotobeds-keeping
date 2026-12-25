// An answer that arrives after its screen was left is dropped: a surface or a sheet fetched for a screen the player has
// gone from is not laid over wherever they are now. The opening clearing on top is not somewhere they have gone.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { BackRoomState } from '../../src/backroom/state';
import { openBottle } from '../../src/bottle/open';
import { counterFrom } from '../../src/counter/facts';
import { OpeningState } from '../../src/counter/opening/opening';
import { endSlot } from '../../src/counter/time/end';
import { openCase } from '../../src/diagnosis/open';
import { openForgetting } from '../../src/forgetting/open';
import { StateStack, type PageState } from '../../src/shell/stack';
import { openThreading } from '../../src/threading/open';
import { openUnthreading } from '../../src/unthreading/open';
import { asDom, FakeDocument, FakeElement, holdFetch, stubObserver, tap } from '../dom';
import bryonyState from '../counter/fixtures/bryony_state.json';
import endAfternoon from '../counter/fixtures/end_slot_preview_afternoon.json';
import endMorning from '../counter/fixtures/end_slot_preview_morning.json';
import caseJson from '../diagnosis/fixtures/case_bryony.json';
import namedResult from '../opening/fixtures/named_result.json';
import kitJson from '../backroom/fixtures/night_slack_kit.json';
import kitCordJson from '../backroom/fixtures/kit_cord.json';

stubObserver();
(globalThis as { getComputedStyle?: unknown }).getComputedStyle = () => ({ getPropertyValue: () => '' }); // the back room measures its pegs
const plain: PageState = { covers: true, enter() {}, exit() {} };
const bryony = counterFrom(bryonyState as StateView);

function shop() {
  const doc = new FakeDocument();
  (globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  stack.push(plain);
  return { stack, root };
}

const job = { job: { threading: 'x', release: 'x', calling: 'x', forgetting: 'x' } } as unknown as { job: never }; // only the table's id is read before the answer -- the rest of the job is not reached
const at = { saveId: 7, commands: 3, ...job };
const control = {} as HTMLElement;
const openers: Record<string, (stack: StateStack) => Promise<unknown>> = {
  diagnosis: (s) => openCase(s, 7, 3, bryony.visit!, () => {}),
  threading: (s) => openThreading(s, at, () => {}),
  unthreading: (s) => openUnthreading(s, at, () => {}),
  bottle: (s) => openBottle(s, at, () => {}),
  forgetting: (s) => openForgetting(s, at, () => {}),
  'the End sheet': (s) => endSlot(s, bryony, () => assert.fail('nothing is sent'), control),
};
const bodies: Record<string, unknown> = { 'the End sheet': endMorning };
for (const [name, open] of Object.entries(openers)) {
  const { stack } = shop();
  const server = holdFetch();
  const opened = open(stack);
  const title: PageState = { ...plain };
  stack.replace(title);
  await server.answer(200, bodies[name] ?? caseJson);
  assert.notEqual(await opened, false, `${name}: a dropped answer is no failed tap`);
  assert.ok(stack.depth === 1 && stack.top() === title, `${name}: nothing is laid over the screen the player went to`);
  server.restore();
}

// End with nothing to lose, left before the preview is back: nothing is sent.
{
  const { stack } = shop();
  const server = holdFetch();
  const ended = endSlot(stack, bryony, () => assert.fail('a command sent from a screen already left'), control);
  stack.replace({ ...plain });
  await server.answer(200, endAfternoon);
  await ended;
  server.restore();
}

// A tap while the opening clears is answered: the opening going is not the player going.
{
  const { stack, root } = shop();
  const real = globalThis.setTimeout;
  const timers: (() => void)[] = [];
  stack.push(new OpeningState(stack, counterFrom((namedResult as CommandResult).state), () => {}, 99));
  globalThis.setTimeout = ((fn: () => void) => timers.push(fn)) as unknown as typeof setTimeout; // holds the timer -- the test runs it
  tap(root.kids.at(-1) as FakeElement, '.open');
  globalThis.setTimeout = real;
  const server = holdFetch();
  const opened = openCase(stack, 7, 3, bryony.visit!, () => {});
  timers.forEach((fn) => fn());
  await server.answer(200, caseJson);
  await opened;
  assert.equal(stack.depth, 2, 'the case opens over the counter');
  server.restore();
}

// A ring's screen, asked for from the back room and answered after the player left it.
{
  const { stack, root } = shop();
  const server = holdFetch();
  stack.push(new BackRoomState(stack, 1, { sync: () => {}, send: () => {}, back: () => {}, late: () => {} }));
  await server.answer(200, kitJson);
  await server.answer(200, { jars: [] });
  tap(root.kids.at(-1) as FakeElement, '[data-action="renew_slip"]');
  stack.pop();
  await server.answer(200, kitCordJson);
  assert.ok(stack.depth === 1 && stack.top() === plain, 'no ring screen over the counter');
  server.restore();
}
