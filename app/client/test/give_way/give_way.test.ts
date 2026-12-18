// The give-way choice, from real API output (Wat's three rings on day 40): each remedy says what it costs in the server's
// days, the teaching line shows while the server says it is the first time and not after, and a remedy of another case
// says nothing. The grid's foot names every ring due this week from the first draw, before any row is chosen.
import assert from 'node:assert/strict';
import type { CaseView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import type { Ui } from '../../src/diagnosis/draw/control';
import { GIVE_WAY_TEACHING, wayCostText, wayRingsText } from '../../src/diagnosis/draw/remedies';
import { drawSurface } from '../../src/diagnosis/draw/surface';
import { EMPTY_PLAN, readingOf } from '../../src/diagnosis/reading';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import chosen from './fixtures/wat_sedge_choice.json';
import bryonyState from '../counter/fixtures/bryony_state.json';

const visit = counterFrom(chosen as StateView).visit!;
const way = visit.give_way!;
const remedies = way.costs.map((c) => ({ id: c.remedy, name: c.remedy, treats: [] }));
const table: CaseView = { id: visit.case!, features: [], conditions: [], remedies, dilemma: false };

const texts = (v: typeof visit): { teaching: string[]; costs: string[]; foot: string[] } => {
  const ui: Ui = { table, plan: EMPTY_PLAN, reading: readingOf(table, EMPTY_PLAN.marks), step: null, guided: false, locked: false, fizzled: null, act: () => undefined };
  const surface = asFake(drawSurface(asDoc(new FakeDocument()), ui, v, null, false, { back: () => undefined, done: () => undefined }));
  const of = (cls: string) => surface.all().filter((e: FakeElement) => e.className.split(' ').includes(cls)).map((e) => e.text);
  return { teaching: of('dx-teach'), costs: of('way-cost'), foot: of('dx-way-rings') };
};

assert.deepEqual(way.costs.map((c) => [c.remedy, c.kind]), [
  ['ferry_lapse', 'lapse'], ['ferry_release', 'release'], ['alms_lapse', 'lapse'], ['alms_release', 'release'],
  ['girl_lapse', 'lapse'], ['girl_release', 'release']]);
assert.deepEqual(way.costs.map(wayCostText), [
  'Costs nothing · lapses Mon 16 Mar', 'Takes a night and the next morning · by Mon 16 Mar',
  'Costs nothing · lapses Fri 20 Mar', 'Takes a night and the next morning · by Mon 16 Mar',
  'Costs nothing · lapses Fri 20 Mar', 'Takes a night and the next morning · by Mon 16 Mar']);

const FOOT = "Any ring you don't let go still needs tying again: the ferryman's keeping by Sunday 15 March, the almswoman's keeping by Thursday 19 March, and the miller's girl's keeping by Thursday 19 March.";
assert.equal(wayRingsText(way.rings), FOOT);
assert.equal(wayRingsText(way.rings.slice(0, 1)), "Any ring you don't let go still needs tying again: the ferryman's keeping by Sunday 15 March.", 'one ring: no "and"');
assert.equal(wayRingsText(way.rings.slice(0, 2)), "Any ring you don't let go still needs tying again: the ferryman's keeping by Sunday 15 March and the almswoman's keeping by Thursday 19 March.", 'two rings: "and" with no comma');
assert.equal(wayRingsText([]), null);

const first = texts(visit);
assert.deepEqual(first.foot, [FOOT], 'the foot shows with no remedy chosen');
assert.deepEqual(texts({ ...visit, give_way: { ...way, first: false } }).foot, [FOOT], 'the foot is not the once-only teaching');
assert.deepEqual(texts({ ...visit, give_way: { ...way, rings: [] } }).foot, [], 'no ring due this week, no foot');
assert.deepEqual(first.teaching, [GIVE_WAY_TEACHING]);
assert.equal(GIVE_WAY_TEACHING, 'Either way, what the ring holds back comes back. Giving way costs you nothing: the ring comes undone by itself on the day shown. Releasing it takes a night and the next morning, and must be done by the day shown.');
assert.deepEqual(first.costs, way.costs.map(wayCostText), 'one cost under each button, in the case order');
assert.deepEqual(texts({ ...visit, give_way: { ...way, first: false } }).teaching, [], 'the teaching comes once');
assert.deepEqual(texts({ ...visit, give_way: null }), { teaching: [], costs: [], foot: [] }, 'a case with no such choice says nothing');
assert.equal(counterFrom(bryonyState as StateView).visit!.give_way, null);
