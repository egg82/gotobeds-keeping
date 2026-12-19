// A villager's full name starts with a word the shop never uses (Pellam Cobb is "Mr Cobb"): every screen that names someone
// short says the API's `called`, and none cuts the full `name` itself.
import assert from 'node:assert/strict';
import type { GrimoireView, LedgerView, ScheduleView, SourceView, StateView } from '../../../src/api';
import { callFacts } from '../../../src/backroom/facts';
import { weekOf } from '../../../src/counter/calendar';
import { counterFrom } from '../../../src/counter/facts';
import { rowOf } from '../../../src/counter/make/rows';
import { sourceText } from '../../../src/counter/needs';
import { heldForText, sourceRowOf } from '../../../src/counter/source/rows';
import { choiceSpecs, heldText } from '../../../src/counter/talk/choices';
import { noteOf } from '../../../src/counter/talk/ledger';
import { letGoLines } from '../../../src/counter/time/letgo';
import { letItGoLines } from '../../../src/counter/time/let-it-go';
import { drawStrip } from '../../../src/counter/time/strip';
import { sectionsOf } from '../../../src/grimoire/model';
import { FakeDocument, asDoc, asFake } from '../../dom';
import customerHere from '../fixtures/state_commission_due_today.json';
import lapsing from '../fixtures/lapse/state_commission_lapsing.json';
import endMorning from '../fixtures/end_slot_preview_morning.json';
import watTold from '../../grimoire/fixtures/wat_told.json';
import lastChance from '../../grimoire/fixtures/bryony_last_chance.json';
import bryonyAtCounter from '../../source/fixtures/bryony_at_counter.json';
import scheduleOne from '../fixtures/schedule/day_one.json';
import teaAfternoon from '../../make/fixtures/tea_afternoon.json';

const cobb = { id: 'cobb', name: 'Pellam Cobb', called: 'Mr Cobb', portrait: null };
const said = (texts: string[]): string => texts.join(' | ');
const clean = (text: string): void => assert.ok(!text.includes('Pellam'), `the full first name leaked: ${text}`);

// The ledger note: who it was made for, and the let-it-go ask and the move-aside that name him.
const entry = (customerHere as StateView).ledger[0]!;
const owed: LedgerView = { ...entry, villager: cobb, calls_back: { day: entry.due, slot: 'morning' } as never,
  let_go: { promise_broken: true, ordinary_customer: false, ring: null, promise: null, no_second_chance: null } };
const note = noteOf(owed, 0);
assert.equal(note.letGo?.first, 'Mr Cobb');
assert.ok(note.due.startsWith('Mr Cobb calls back'), note.due);
const moved = noteOf({ ...entry, asidable: false, move: { source: 's', remedy: { id: 'r', name: 'Tea', kind: 'remedy' }, villager: cobb } as never }, 0);
assert.equal(moved.move?.who, 'Mr Cobb');

// The let-it-go sheet.
const letIt = letItGoLines({ visit: 'v', first: 'Mr Cobb', view: { promise_broken: true, ordinary_customer: false, ring: 'The band', promise: null, no_second_chance: cobb } });
assert.ok(letIt.at(-1)!.startsWith("Mr Cobb won't offer"), said(letIt));

// The talk choices: the let-go button and the held-at-the-counter note.
const here = counterFrom(customerHere as StateView).visit!;
const atCobb = { ...here, who: [cobb] };
assert.equal(heldText(atCobb), 'Mr Cobb is still waiting at the counter.');
const labels = choiceSpecs({ ...atCobb, kind: 'diagnosis', deferrable: false, guided: false, terms: null } as never).map((s) => s.label);
assert.ok(labels.some((l) => l === 'Let Mr Cobb go'), said(labels));
labels.forEach(clean);

// What ending the slot passes unseen.
const preview = endMorning as Parameters<typeof letGoLines>[0];
const slot = { ...counterFrom(customerHere as StateView).slot, id: 'morning', label: 'Morning' };
const unseen = { beat: 'a_scene', kind: 'scene', effect: 'unseen', due: null, takes: [], who: [cobb] } as never;
const passes = letGoLines({ ...preview, ahead: [unseen] }, slot).map((p) => JSON.stringify(p)).join('');
assert.ok(passes.includes('with Mr Cobb'), passes);
clean(passes);

// The supplies sheet: a held ingredient's owner, a trade's seller, a forager's basket.
const lettice = { item: { id: 'sage', name: 'Sage', kind: 'ingredient' as const }, villager: cobb, work: 'forgetting' as const, remedy: null };
assert.equal(heldForText([lettice]), "Mr Cobb's forgetting needs it.");
const trade = { kind: 'trade', name: null, who: cobb, slot: null, weekdays: [], tended_this_week: null } as SourceView;
assert.equal(sourceText(trade), 'Traded by Mr Cobb');
const asked = counterFrom(bryonyAtCounter as StateView).sourcing.find((s) => s.id === 'bryony_sundew')!;
const basket = sourceRowOf({ ...asked, brought_by: cobb }).when ?? '';
assert.ok(basket.startsWith("In Mr Cobb's basket"), basket);

// The Mortar card: who each make is owed to.
const tea = (teaAfternoon as StateView).recipes[0]!;
assert.equal(rowOf({ ...tea, owed_to: [{ ...tea.owed_to[0]!, villager: cobb }] }).owedTo[0]?.who, 'Mr Cobb');

// The back room: the let-go ask on a calling's slip.
const before = counterFrom(customerHere as StateView);
void before;
const calling = { visit: 'v', calling: 'c', ring: 'r', name: 'The band', left_with_you: 'the band', villager: cobb, due: null, stays_until: entry.due,
  let_go: { promise_broken: false, ordinary_customer: false, ring: 'The band', promise: null, no_second_chance: null }, hours: 6, years: 3, workable: true,
  refused: null, sticks_mark: null, mark_on: null, flips_mark: false, first: true };
const costs = (lapsing as StateView).costs;
assert.equal(callFacts(calling as never, [], costs, null).letGo?.first, 'Mr Cobb');

// The grimoire: a held line's note and a way's last-chance foot.
const inCobb = (view: unknown): GrimoireView => {
  const v = structuredClone(view) as GrimoireView;
  for (const c of v.customers) for (const e of c.entries) if (e.who !== null) e.who = cobb;
  for (const w of v.ways) if (w.reach?.who != null) w.reach.who = cobb;
  return v;
};
const lines = (view: GrimoireView): string[] => sectionsOf(view).flatMap((s) => s.pages).flatMap((p) => (p.kind === 'page' ? [...p.lines.map((l) => l.note ?? ''), p.reach?.text ?? ''] : []));
const wat = lines(inCobb(watTold));
assert.ok(wat.some((n) => n.startsWith('Mr Cobb, ')), said(wat));
wat.forEach(clean);
const last = lines(inCobb(lastChance));
assert.ok(last.some((n) => n.startsWith('Last chance: Mr Cobb')), said(last));
last.forEach(clean);

// The week strip: a deadline names him.
const week = counterFrom(lapsing as StateView).week.map((d, i) => (i === 3 ? { ...d, due: [cobb] } : d));
const strip = asFake(asFake(drawStrip(asDoc(new FakeDocument()), week, null)).kids[0] as never);
const dues = strip.kids.flatMap((k) => (typeof k === 'string' ? [] : k.kids.map((x) => (typeof x === 'string' ? x : x.className + ':' + x.text)))).filter((t) => t.startsWith('due:'));
assert.deepEqual(dues, ['due:Mr Cobb due']);

// The calendar: a forager's basket.
const sched = structuredClone(scheduleOne) as ScheduleView;
sched.certain[1]!.arrivals.push({ by: 'forage', ref: 'cobb', name: 'Pellam Cobb', who: cobb, ingredients: [], wanted_by: [] });
const goods = weekOf(counterFrom(customerHere as StateView), [], sched).flatMap((s) => s.goods.map((g) => g.text));
assert.ok(goods.includes("Mr Cobb's basket: "), said(goods));
