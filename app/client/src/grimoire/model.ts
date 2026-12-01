// The grimoire as pages to lay out: the API's pages grouped into sections, each entry with the state and short note the
// page writes beside it, and which leaves a spread shows. Pure, so the tests read it from captured API output. Nothing
// here decides what is known; the API does.
import type { BlankListView, EntryView, GrimoireView, WayPageView } from '../api';
import { dayText } from '../counter/facts';

export type SectionId = 'ingredients' | 'customers' | 'notes';

/** How an entry stands: `known` on the page from the start, `held` written since, `guess` and `open` (a gap) standing,
 * `struck` a guess crossed out, `answered` a gap a later entry answers, `margin` Ebba's hand, `blank` a piece of a way
 * not written yet (its words are not sent). */
export type LineState = 'known' | 'held' | 'guess' | 'open' | 'struck' | 'answered' | 'margin' | 'blank';

export interface Line {
  id: string;
  text: string;
  state: LineState;
  /** The small note under it: who wrote it in and when, or how it stands; null for none. */
  note: string | null;
  /** A case record's lines under what was asked, in the shopkeeper's hand; absent on any other entry. */
  record?: string[];
}

export interface PageLeaf {
  kind: 'page';
  section: SectionId;
  id: string;
  title: string;
  /** The page's picture: an ingredient's icon or a villager's face, or null. */
  art: { kind: 'icons' | 'faces'; id: string } | null;
  /** An ingredient's tags as written, or "not known yet"; null on a villager's page. */
  tags: string | null;
  /** A villager's account-book page, copied in. */
  book: { trades: string; history: string[]; ebba: string[] } | null;
  lines: Line[];
  /** A way's page in Ebba's notes: whether it can still be finished, said at its foot (the date as the calendar and
   * the ledger write one); null elsewhere, and while the way's end is not known (`reach` null). */
  reach: { state: 'finished' | 'open' | 'last' | 'closed'; text: string } | null;
}

/** Ebba's loose sheet headed "if nobody minded": a numbered line per name in the shopkeeper's hand, blank lines that
 * never say whose they will be, and the shopkeeper's own line last. */
export interface ListLeaf {
  kind: 'list';
  section: 'notes';
  id: 'blank_list';
  title: string;
  /** A name is written: pinned at the front of her notes from then on. Before that it lies loose at their back. */
  pinned: boolean;
  lines: { text: string | null; note: string | null; yours: boolean }[];
}

/** What a spread can hold: a page, or Ebba's loose sheet. */
export type Leaf = PageLeaf | ListLeaf;

export interface Section {
  id: SectionId;
  label: string;
  pages: Leaf[];
}

/** Ebba's heading, in her hand. */
export const LIST_TITLE = 'if nobody minded';

/** Where the reader is: a section, and the first page shown. */
export interface At {
  section: number;
  page: number;
}

const SHORT_DAY = (weekday: string): string => weekday.slice(0, 1).toUpperCase() + weekday.slice(1, 3);

/** What a diagnosis came to, as the shopkeeper writes it under what was asked. */
export const REAL_TROUBLE = 'It wasn\'t what I was asked for. It was what was wrong.';
export const NOT_SEEN_TO = 'Not seen to.';

function recordLines(r: NonNullable<EntryView['record']>): string[] {
  if (!r.seen_to) return [NOT_SEEN_TO];
  const lines = [r.found === null ? null : `Found: ${r.found}`, r.gave === null ? null : `Gave: ${r.gave}`, r.went,
    r.real_trouble ? REAL_TROUBLE : null];
  return lines.filter((x) => x !== null);
}

function lineOf(entry: EntryView): Line {
  const base = { id: entry.id, text: entry.text, ...(entry.record === null ? {} : { record: recordLines(entry.record) }) };
  if (entry.hand === 'ebba') return { ...base, state: 'margin', note: null };
  if (entry.kind === 'guess') return entry.closed_by === null ? { ...base, state: 'guess', note: 'a guess' } : { ...base, state: 'struck', note: 'struck' };
  if (entry.kind === 'gap') return entry.closed_by === null ? { ...base, state: 'open', note: 'open' } : { ...base, state: 'answered', note: 'answered' };
  if (entry.written === null) return { ...base, state: 'known', note: null };
  const day = SHORT_DAY(entry.written.weekday);
  return { ...base, state: 'held', note: entry.who === null ? day : `${entry.who.name.split(' ')[0] ?? entry.who.name}, ${day}` };
}

function tagsText(tags: { name: string }[] | null, learned: { weekday: string } | null): string {
  if (tags === null) return 'not known yet';
  const names = tags.length === 0 ? 'none' : tags.map((t) => t.name).join(' · ');
  return learned === null ? names : `${names} (learned by use, ${SHORT_DAY(learned.weekday)})`;
}

function reachOf(reach: WayPageView['reach']): PageLeaf['reach'] {
  if (reach === null) return null;
  if (reach.status === 'open') return { state: 'open', text: 'Still open' };
  if (reach.status === 'finished') return { state: 'finished', text: 'Finished' };
  if (reach.status === 'closed') return { state: 'closed', text: 'Too late to finish' };
  const parts = [reach.who === null ? null : reach.who.name.split(' ')[0] ?? reach.who.name, reach.by === null ? null : `by ${dayText(reach.by)}`];
  return { state: 'last', text: `Last chance: ${parts.filter((x) => x !== null).join(', ')}` };
}

function wayOf(p: WayPageView): PageLeaf {
  const lines: Line[] = p.pieces.map((x) => {
    if (x.text === null) return { id: x.id, text: '', state: 'blank', note: null };
    if (x.hand === 'ebba') return { id: x.id, text: x.text, state: 'margin', note: null };
    return { id: x.id, text: x.text, state: 'held', note: x.written === null ? null : SHORT_DAY(x.written.weekday) };
  });
  return {
    kind: 'page', section: 'notes', id: p.patron.id, title: p.patron.name,
    art: p.patron.portrait === null ? null : { kind: 'faces', id: p.patron.portrait }, tags: null, book: null, lines,
    reach: reachOf(p.reach),
  };
}

function listOf(view: BlankListView): ListLeaf {
  const lines = view.lines.map((l) => ({ text: l.name, note: l.written === null ? null : SHORT_DAY(l.written.weekday), yours: l.yours }));
  return { kind: 'list', section: 'notes', id: 'blank_list', title: LIST_TITLE, pinned: view.pinned, lines };
}

/** Ebba's notes: the way pages, with her list pinned in front once a name is on it and loose at the back before. */
function notesOf(view: GrimoireView): Leaf[] {
  const ways: Leaf[] = view.ways.map(wayOf);
  if (view.blank_list === null) return ways;
  const sheet = listOf(view.blank_list);
  return sheet.pinned ? [sheet, ...ways] : [...ways, sheet];
}

/** The sections that have any page, ingredients first. */
export function sectionsOf(view: GrimoireView): Section[] {
  const ingredients: PageLeaf[] = view.ingredients.map((p) => ({
    kind: 'page', section: 'ingredients', id: p.ingredient.id, title: p.ingredient.name,
    art: p.ingredient.icon === null ? null : { kind: 'icons', id: p.ingredient.icon },
    tags: tagsText(p.tags, p.tags_learned), book: null, lines: p.entries.map(lineOf), reach: null,
  }));
  const customers: PageLeaf[] = view.customers.map((p) => ({
    kind: 'page', section: 'customers', id: p.villager.id, title: p.villager.name,
    art: p.villager.portrait === null ? null : { kind: 'faces', id: p.villager.portrait }, tags: null,
    book: p.book === null ? null : { trades: p.book.trades, history: p.book.history, ebba: p.book.ebba },
    lines: p.entries.map(lineOf), reach: null,
  }));
  const all: Section[] = [{ id: 'ingredients', label: 'Ingredients', pages: ingredients }, { id: 'customers', label: 'Customers', pages: customers },
    { id: 'notes', label: "Ebba's notes", pages: notesOf(view) }];
  return all.filter((s) => s.pages.length > 0);
}

/** `at` brought inside the sections: on a wide screen a spread starts on an even page. */
export function settle(sections: Section[], at: At, wide: boolean): At {
  const section = Math.min(Math.max(at.section, 0), Math.max(sections.length - 1, 0));
  const count = sections[section]?.pages.length ?? 0;
  const page = Math.min(Math.max(at.page, 0), Math.max(count - 1, 0));
  return { section, page: wide ? page - (page % 2) : page };
}

/** The leaves shown at `at`: two facing pages on a wide screen, one on a phone. */
export function spreadAt(sections: Section[], at: At, wide: boolean): Leaf[] {
  const { section, page } = settle(sections, at, wide);
  const pages = sections[section]?.pages ?? [];
  return pages.slice(page, page + (wide ? 2 : 1));
}

/** A spread (or page) forward or back, within the section; null when there is none that way. */
export function turned(sections: Section[], at: At, step: 1 | -1, wide: boolean): At | null {
  const here = settle(sections, at, wide);
  const next = { section: here.section, page: here.page + step * (wide ? 2 : 1) };
  const count = sections[here.section]?.pages.length ?? 0;
  return next.page < 0 || next.page >= count ? null : next;
}

/** "pp. 3–4 of 7", or "p. 3 of 7" for a single page. */
export function pagesLabel(sections: Section[], at: At, wide: boolean): string {
  const here = settle(sections, at, wide);
  const count = sections[here.section]?.pages.length ?? 0;
  const shown = spreadAt(sections, here, wide).length;
  return shown > 1 ? `pp. ${here.page + 1}–${here.page + shown} of ${count}` : `p. ${here.page + 1} of ${count}`;
}
