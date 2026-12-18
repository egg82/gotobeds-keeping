// The grimoire's pages from captured API output: sections in order, entries in the API's order with their state and note,
// tags unknown until the API knows them, and the spread turning two pages at a time on a wide screen and one on a phone.
import assert from 'node:assert/strict';
import type { GrimoireView } from '../../src/api';
import { LIST_TITLE, pagesLabel, sectionsOf, spreadAt, turned, type Leaf, type ListLeaf, type PageLeaf } from '../../src/grimoire/model';
import dayOne from './fixtures/day_one.json';
import saltedEel from './fixtures/salted_eel.json';
import watTold from './fixtures/wat_told.json';
import lastChance from './fixtures/bryony_last_chance.json';
import tooLate from './fixtures/bryony_too_late.json';
import letticeNamed from './fixtures/lettice_named.json';

const page = (l: Leaf | undefined): PageLeaf => {
  assert.ok(l !== undefined && l.kind === 'page');
  return l;
};

const one = sectionsOf(dayOne as GrimoireView);
assert.deepEqual(one.map((s) => s.id), ['ingredients', 'customers'], 'nobody met yet: only the keeper is among the customers');
assert.deepEqual(one[1]!.pages.map((p) => p.title), ['Ebba']);
const pages = one[0]!.pages;
assert.deepEqual(pages.map((p) => p.title), ['Angelica', 'Bog myrtle', 'Comfrey', 'Sage', 'Salt', 'Valerian']);
const valerian = page(pages.find((p) => p.id === 'valerian'));
assert.equal(valerian.tags, 'sleep');
assert.deepEqual(valerian.lines.map((l) => [l.state, l.note]), [['margin', null], ['open', 'open']], 'Ebba in the margin, then the gap');
assert.equal(page(pages.find((p) => p.id === 'salt')).tags, 'not known yet', 'unknown, never guessed');

const salted = sectionsOf(saltedEel as GrimoireView);
assert.deepEqual(salted.map((s) => s.label), ['Ingredients', 'Customers', "Ebba's notes"]);
const salt = page(salted[0]!.pages.find((p) => p.id === 'salt'));
assert.equal(salt.tags, 'binding (learned by use, Tue 3 Feb)');
const eel = page(salted[0]!.pages.find((p) => p.id === 'cold_eel'));
assert.deepEqual(eel.lines.map((l) => [l.id, l.state, l.note]),
  [['eel_step', 'held', 'Wilf, Mon 2 Feb'], ['eel_why', 'open', 'open'], ['eel_salted', 'held', 'Tue 3 Feb']],
  'salting the eel writes its entry, dated, with nobody to name');
const bryony = page(salted[1]!.pages.find((p) => p.id === 'bryony'));
assert.ok(bryony.book !== null && bryony.book.trades.length > 0 && bryony.book.ebba.length > 0, 'the account-book page is on her grimoire page');
assert.equal(bryony.art?.kind, 'faces');

const wat = page(sectionsOf(watTold as GrimoireView)[1]!.pages.find((p) => p.id === 'wat'));
assert.deepEqual(wat.lines.map((l) => [l.id, l.state]),
  [['wat_horses', 'held'], ['wat_age', 'held'], ['wat_sedge_kit', 'held'], ['wat_michaelmas', 'held'], ['wat_nonsense', 'answered'],
    ['wat_kit_wants', 'held'], ['case_wat_kit_renewal', 'held']],
  'what meeting him showed, then the gap, answered below it, and the case is recorded last');
assert.ok(wat.lines.slice(0, 6).every((l) => l.record === undefined), 'only a case record carries record lines');
const sent = (villager: string, id: string): string[] | undefined =>
  (watTold as GrimoireView).customers.find((p) => p.villager.id === villager)?.entries.find((e) => e.id === id)?.record?.lines;
const watSent = sent('wat', 'case_wat_kit_renewal');
assert.ok(watSent !== undefined && watSent.length === 4, 'found, what was done, how it went, the real trouble');
assert.deepEqual(wat.lines[6]!.record, watSent, 'the record draws the lines the API sends, in order');
const toms = page(sectionsOf(watTold as GrimoireView)[1]!.pages.find((p) => p.id === 'bryony'));
assert.deepEqual(toms.lines.map((l) => [l.id, l.record]),
  [['case_bryony_gran_tired', sent('bryony', 'case_bryony_gran_tired')], ['bryony_tom_lady_day', undefined],
    ['case_bryony_tom_cough', sent('bryony', 'case_bryony_tom_cough')]],
  'her first visit, answered at the counter, then the wedding she told you of, then the case');
assert.equal(toms.lines[2]!.record?.length, 1, 'lapsed: one line, and nothing more');

// Spreads: two facing pages on a wide screen, one on a phone; no turn past either end.
const at = { section: 0, page: 0 };
assert.deepEqual(spreadAt(one, at, true).map((l) => l.id), ['angelica', 'bog_myrtle']);
assert.deepEqual(spreadAt(one, at, false).map((l) => l.id), ['angelica']);
assert.equal(turned(one, at, -1, true), null);
assert.deepEqual(turned(one, at, 1, true), { section: 0, page: 2 });
assert.deepEqual(turned(one, at, 1, false), { section: 0, page: 1 });
assert.equal(turned(one, { section: 0, page: 4 }, 1, true), null, 'the last spread');
assert.deepEqual(spreadAt(one, { section: 0, page: 3 }, true).map((l) => l.id), ['comfrey', 'sage'], 'a wide spread starts on an even page');
assert.equal(pagesLabel(one, at, true), 'pp. 1–2 of 6');
assert.equal(pagesLabel(one, { section: 0, page: 5 }, false), 'p. 6 of 6');

// Ebba's notes: a page per way, Ebba's own line in the margin, the pieces not yet written as blank lines whose words
// never arrive, and the foot saying whether the way can still be finished.
const notes = (view: unknown) => sectionsOf(view as GrimoireView).find((s) => s.id === 'notes');
assert.equal(notes(dayOne), undefined, 'no patron met yet: no notes section');
const last = notes(lastChance)!;
assert.equal(last.label, "Ebba's notes");
assert.equal(notes({ ...(lastChance as GrimoireView), forgot_ebba: true })!.label, 'Notes in another hand',
  'once the shopkeeper has forgotten her, the notes are nobody they remember');
const bryonyWay = page(last.pages.find((p) => p.id === 'bryony'));
assert.deepEqual(bryonyWay.lines.map((l) => l.state), ['margin', 'held', 'blank', 'blank', 'held', 'blank']);
assert.ok(bryonyWay.lines.filter((l) => l.state === 'blank').every((l) => l.text === ''), 'a blank piece shows no words');
assert.deepEqual(bryonyWay.reach, { state: 'last', text: 'Last chance: Bryony, by Monday 23 March' });
// The captured last chance with the API's slot set, as for a chance that ends with that day's morning.
const midDay = lastChance as GrimoireView;
const endsMorning = { ...midDay, ways: midDay.ways.map((w) => (w.reach?.status === 'last_chance' ? { ...w, reach: { ...w.reach, slot: 'morning' as const } } : w)) };
assert.deepEqual(page(notes(endsMorning)!.pages.find((p) => p.id === 'bryony')).reach,
  { state: 'last', text: 'Last chance: Bryony, by the end of the morning on Monday 23 March' });
assert.deepEqual(page(notes(tooLate)!.pages.find((p) => p.id === 'bryony')).reach, { state: 'closed', text: 'Too late to finish' });
assert.deepEqual(page(notes(watTold)!.pages.find((p) => p.id === 'bryony')).reach, { state: 'open', text: 'Still open' });
const watWays = notes(watTold)!.pages;
assert.deepEqual(watWays.map((p) => p.id), ['bryony', 'wat', 'blank_list'], 'in content order, each patron once met; her list loose at the back');
const watWay = page(watWays.find((p) => p.id === 'wat'));
assert.deepEqual(watWay.lines.map((l) => [l.state, l.note]), [['margin', null], ['held', 'Tue 10 Feb'], ['blank', null], ['blank', null]]);
assert.deepEqual(watWay.reach, { state: 'open', text: 'Still open' }, 'his teaching finishes it, and no visit on the calendar yet closes it');

// Ebba's list: loose at the back of her notes with every line blank, then pinned at the front once a name is written,
// the name on the first line in the shopkeeper's hand with its day, and the shopkeeper's own line last.
const sheetIn = (view: unknown): ListLeaf => {
  const found = notes(view)!.pages.find((p) => p.kind === 'list');
  assert.ok(found !== undefined && found.kind === 'list');
  return found;
};
const loose = sheetIn(watTold);
assert.equal(loose.pinned, false);
assert.ok(loose.lines.every((l) => l.text === null && l.note === null), 'nothing written: every line blank');
const named = sheetIn(letticeNamed);
assert.deepEqual(notes(letticeNamed)!.pages.map((p) => p.id), ['blank_list', 'bryony', 'wat', 'lettice'], 'pinned at the front of the notes');
assert.equal(named.title, LIST_TITLE);
assert.deepEqual(named.lines.map((l) => [l.text, l.note, l.yours]),
  [['Lettice Crane', 'Fri 27 Feb', false], [null, null, false], [null, null, false], [null, null, false], [null, null, true]]);
