// The grimoire's spread, after the screen mock-up's section 4: section tabs and the page count with its turns, an index
// of the section's pages, then the leaves. The shopkeeper's hand is upright ink with a small note under each entry;
// Ebba's is the account book's slanted violet hand, set in the margin.
import { sprite } from '../counter/art';
import { el } from '../counter/dom';
import { pagesLabel, settle, spreadAt, turned, type At, type Leaf, type Line, type Section } from './model';

export interface Turns {
  go(at: At): void;
}

function navButton(doc: Document, label: string, to: At | null, turns: Turns, aria?: string): HTMLElement {
  const button = el(doc, 'button', 'obj pb', label);
  button.type = 'button';
  if (aria !== undefined) button.setAttribute('aria-label', aria);
  if (to === null) button.setAttribute('aria-disabled', 'true');
  else button.addEventListener('click', () => turns.go(to));
  return button;
}

function nav(doc: Document, sections: Section[], at: At, wide: boolean, turns: Turns): HTMLElement {
  const bar = el(doc, 'div', 'g-nav');
  bar.setAttribute('role', 'group');
  bar.setAttribute('aria-label', 'Sections');
  sections.forEach((s, i) => {
    const tab = navButton(doc, s.label, i === at.section ? null : { section: i, page: 0 }, turns);
    tab.removeAttribute('aria-disabled');
    tab.setAttribute('aria-pressed', String(i === at.section));
    bar.append(tab);
  });
  bar.append(el(doc, 'span', 'pp', pagesLabel(sections, at, wide)),
    navButton(doc, '‹', turned(sections, at, -1, wide), turns, wide ? 'Previous pages' : 'Previous page'),
    navButton(doc, '›', turned(sections, at, 1, wide), turns, wide ? 'Next pages' : 'Next page'));
  return bar;
}

function index(doc: Document, section: Section, at: At, wide: boolean, turns: Turns): HTMLElement {
  const shown = new Set(spreadAt([section], { section: 0, page: at.page }, wide).map((l) => l.id));
  const list = el(doc, 'div', 'g-index');
  list.setAttribute('aria-label', `${section.label}, A to Z`);
  section.pages.forEach((p, i) => {
    if (shown.has(p.id)) {
      list.append(el(doc, 'b', '', p.title));
      return;
    }
    const jump = el(doc, 'button', 'g-jump', p.title);
    jump.type = 'button';
    jump.addEventListener('click', () => turns.go({ section: at.section, page: i }));
    list.append(jump);
  });
  return list;
}

function line(doc: Document, l: Line): HTMLElement {
  if (l.state === 'margin') return el(doc, 'li', 'margin ebba', l.text);
  if (l.state === 'blank') {
    const blank = el(doc, 'li', 'is-blank');
    blank.setAttribute('aria-label', 'Not written yet');
    return blank;
  }
  const item = el(doc, 'li', `is-${l.state}`, el(doc, 'span', 'words', l.text));
  if (l.note !== null) item.append(el(doc, 'span', 'st', l.note));
  item.dataset['entry'] = l.id;
  return item;
}

function leaf(doc: Document, page: Leaf): HTMLElement {
  const head = el(doc, 'h4', '');
  if (page.art !== null) head.append(sprite(doc, page.art.kind, page.art.id, page.art.kind === 'faces' ? 'face' : 'icon grade', 'var(--iu)'));
  head.append(el(doc, 'span', '', page.title));
  const box = el(doc, 'section', 'g-leaf', head);
  box.dataset['page'] = page.id;
  if (page.tags !== null) box.append(el(doc, 'p', 'g-tags', el(doc, 'span', 'who', 'Tags '), page.tags));
  if (page.book !== null) {
    box.append(el(doc, 'p', 'g-trades', page.book.trades), ...page.book.history.map((h) => el(doc, 'p', 'g-history', h)));
    box.append(...page.book.ebba.map((label) => el(doc, 'p', 'jar-label ebba', label)));
  }
  if (page.lines.length > 0) box.append(el(doc, 'ul', 'hyp', ...page.lines.map((l) => line(doc, l))));
  if (page.reach !== null) box.append(el(doc, 'p', `g-reach is-${page.reach.state}`, page.reach.text));
  return box;
}

/** The whole spread at `at`; a grimoire with no pages yet is an empty paper page. */
export function drawSpread(doc: Document, sections: Section[], at: At, wide: boolean, turns: Turns): HTMLElement {
  const here = settle(sections, at, wide);
  const body = el(doc, 'div', 'g-body');
  const section = sections[here.section];
  if (section === undefined) {
    body.append(el(doc, 'p', 'g-empty', 'Nothing written yet.'));
    return body;
  }
  const leaves = spreadAt(sections, here, wide).map((l) => leaf(doc, l));
  body.append(nav(doc, sections, here, wide, turns), index(doc, section, here, wide, turns),
    el(doc, 'div', wide ? 'spread' : 'spread single', ...leaves));
  return body;
}
