// Where a picked remedy comes from (#580), from real API output: nothing is said until a remedy is picked, the remedies
// stay unmarked, and the foot then says "From Ebba's shelf, not your stock" or "Must be made · uses …, needs …", keyed on `remedy_from`
// and on the stock (`short`), never on words.
import assert from 'node:assert/strict';
import type { CaseView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { usesNeedsText } from '../../src/counter/needs';
import type { Ui } from '../../src/diagnosis/draw/control';
import { drawSurface, serveHours, sourceLine, squeezeLine } from '../../src/diagnosis/draw/surface';
import { EMPTY_PLAN, pickRemedy, readingOf, type Plan } from '../../src/diagnosis/reading';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import bryonyState from '../counter/fixtures/bryony_state.json';
import customerHere from '../counter/fixtures/customer/at_counter.json';
import served from './fixtures/case_bryony.json';

const bryony = counterFrom(bryonyState as StateView).visit!;
const customer = counterFrom(customerHere as StateView).visit!;
const table = served as CaseView;

// Bryony's sleep tea must be made, and the shop holds its valerian; her other remedies hand nothing over.
assert.deepEqual(bryony.remedy_from.map((f) => [f.remedy, f.kind]), [['sleep_tea', 'made']]);
assert.equal(sourceLine(bryony, null), null, 'nothing before a remedy is picked');
assert.equal(sourceLine(bryony, 'sleep_tea'), 'Must be made · uses valerian');
assert.equal(sourceLine(bryony, 'tonic'), null, 'a remedy with neither source says nothing');
// Every customer's remedy is a jar from the shelf.
assert.ok(customer.remedy_from.length > 0 && customer.remedy_from.every((f) => f.kind === 'shelf'));
assert.equal(sourceLine(customer, customer.remedy_from[0]!.remedy), "From Ebba's shelf, not your stock");

// "uses" for what the stock holds, "needs" for what it lacks, from `short` alone.
const valerian = bryony.remedy_from[0]!.needs[0]!;
const comfrey = { ...valerian, ingredient: { id: 'comfrey', name: 'Comfrey', icon: null }, short: 1 };
assert.equal(usesNeedsText([valerian, comfrey]), 'uses valerian, needs comfrey');
assert.equal(usesNeedsText([{ ...valerian, short: 1 }]), 'needs valerian');
assert.equal(usesNeedsText([{ ...comfrey, count: 2, short: 2 }, valerian]), 'uses valerian, needs comfrey ×2');

// Drawn: the foot carries the line only once the remedy is picked, and no remedy button says where it comes from.
const uiFor = (plan: Plan): Ui => ({ table, plan, reading: readingOf(table, plan.marks), step: null, guided: false, locked: false, fizzled: null, act: () => undefined });
const foot = (plan: Plan): string | undefined => asFake(drawSurface(asDoc(new FakeDocument()), uiFor(plan), bryony, null, false,
  { back: () => undefined, done: () => undefined })).querySelector<FakeElement>('.source')?.text;
assert.equal(foot(EMPTY_PLAN), undefined);
assert.equal(foot(pickRemedy(EMPTY_PLAN, 'sleep_tea')), 'Must be made · uses valerian');
assert.equal(foot(pickRemedy(EMPTY_PLAN, 'tonic')), undefined);
const surface = asFake(drawSurface(asDoc(new FakeDocument()), uiFor(pickRemedy(EMPTY_PLAN, 'sleep_tea')), bryony, null, false,
  { back: () => undefined, done: () => undefined }));
assert.ok(surface.all().filter((e: FakeElement) => e.className.includes('remedy')).every((e) => !e.text.includes('made')),
  'the options stay unmarked');

// The squeeze on a picked remedy (#965) is the API's line, under the controls, and only for the picked remedy.
const line = { id: 'cart_squeeze', speaker: { kind: 'shop' as const, id: null, name: null }, mood: 'neutral', spans: [{ text: 'Wilf is waiting on camphor too, and only one comes before Tuesday 17 March.', cue: null, points_at: [] }], backdrop: null, figures: [], light: null, hand: null };
const squeezed = { ...bryony, remedy_from: bryony.remedy_from.map((f) => ({ ...f, squeeze: line })) };
assert.equal(squeezeLine(bryony, 'sleep_tea'), null, 'no squeeze, no line');
assert.equal(squeezeLine(squeezed, null), null, 'nothing before a remedy is picked');
assert.equal(squeezeLine(squeezed, 'sleep_tea'), 'Wilf is waiting on camphor too, and only one comes before Tuesday 17 March.');
const squeezeFoot = asFake(drawSurface(asDoc(new FakeDocument()), uiFor(pickRemedy(EMPTY_PLAN, 'sleep_tea')), squeezed, null, false,
  { back: () => undefined, done: () => undefined })).querySelector<FakeElement>('.squeeze')?.text;
assert.equal(squeezeFoot, 'Wilf is waiting on camphor too, and only one comes before Tuesday 17 March.');

// A story answer that spends the shop's own time (#1100) shows its hour once picked, from `remedy_from`, and says nothing of a source.
const story = { ...bryony, serve_hours: 0, remedy_from: [{ remedy: 'dry_burn', kind: 'story' as const, hours: 1, needs: [], squeeze: null }] };
assert.equal(serveHours(story, null), 0, 'nothing before a remedy is picked');
assert.equal(serveHours(story, 'dry_burn'), 1);
assert.equal(sourceLine(story, 'dry_burn'), null);
assert.equal(serveHours(customer, customer.remedy_from[0]!.remedy), customer.serve_hours, 'a customer keeps its own hours');
const storyFoot = asFake(drawSurface(asDoc(new FakeDocument()), uiFor(pickRemedy(EMPTY_PLAN, 'dry_burn')), story, null, false,
  { back: () => undefined, done: () => undefined })).querySelector<FakeElement>('.dx-cost')?.text;
assert.ok(storyFoot?.includes('1 h'), 'the foot says what it takes');
