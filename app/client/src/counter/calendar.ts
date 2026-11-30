// The wall calendar: today's page plus the next two days' supply, which the API does not carry yet. Pages with no
// facts are drawn as empty leaves, never filled in.
import { el } from './dom';
import type { Counter } from './facts';

export type Leaf =
  | { kind: 'today'; weekday: string; villageNames: string[]; feast: string | null; moon: string | null }
  | { kind: 'supply'; weekday: string; items: string[] }
  | { kind: 'empty' };

/** The supply days the calendar certainly knows: today's page, then two more. Absent facts leave empty leaves. */
const CERTAIN_DAYS = 2;

export function leavesFor(counter: Counter | null): Leaf[] {
  if (counter === null) return [{ kind: 'empty' }, { kind: 'empty' }, { kind: 'empty' }];
  const today: Leaf = { kind: 'today', ...counter.day };
  const supply: Leaf[] = counter.supply.slice(0, CERTAIN_DAYS).map((d) => ({ kind: 'supply', ...d }));
  while (supply.length < CERTAIN_DAYS) supply.push({ kind: 'empty' });
  return [today, ...supply];
}

function todayLeaf(doc: Document, leaf: Extract<Leaf, { kind: 'today' }>): HTMLElement {
  const page = el(doc, 'li', 'leaf today');
  page.append(el(doc, 'b', 'weekday', leaf.weekday));
  if (leaf.villageNames.length > 0) page.append(el(doc, 'span', 'village', leaf.villageNames.join(', ')));
  if (leaf.feast !== null) page.append(el(doc, 'span', 'feast', leaf.feast));
  if (leaf.moon !== null) page.append(el(doc, 'span', 'moon', leaf.moon));
  return page;
}

function supplyLeaf(doc: Document, leaf: Extract<Leaf, { kind: 'supply' }>): HTMLElement {
  const page = el(doc, 'li', 'leaf supply', el(doc, 'b', 'weekday', leaf.weekday));
  for (const item of leaf.items) page.append(el(doc, 'span', 'item', item));
  return page;
}

function emptyLeaf(doc: Document): HTMLElement {
  const page = el(doc, 'li', 'leaf empty', el(doc, 'span', 'dash', '—'));
  page.setAttribute('aria-label', 'Nothing shown yet');
  return page;
}

export function drawCalendar(doc: Document, counter: Counter | null): HTMLElement {
  const list = el(doc, 'ol', 'wallcal');
  list.setAttribute('aria-label', 'Calendar');
  for (const leaf of leavesFor(counter)) {
    list.append(leaf.kind === 'today' ? todayLeaf(doc, leaf) : leaf.kind === 'supply' ? supplyLeaf(doc, leaf) : emptyLeaf(doc));
  }
  return list;
}
