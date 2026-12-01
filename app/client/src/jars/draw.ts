// The jar shelf, after the screen mock-up's section 7: an earned jar is lit gold glass with Ebba's paper label on it; one
// not yet earned is grey glass under dust with no label at all, its title beneath. A blank label means a memory spent
// (counter/make/labels.ts), so no jar here ever carries one. A spoiler's jar (an ending) shows only dust until earned.
import type { AchievementView } from '../api';
import { sprite } from '../counter/art';
import { el } from '../counter/dom';

const JAR_SCALE = 'calc(var(--iu) * 4)';

function jar(doc: Document, j: AchievementView): HTMLElement {
  const glass = j.earned
    ? el(doc, 'div', 'glass', sprite(doc, 'icons', 'jar_gold', 'lit', JAR_SCALE), el(doc, 'span', 'jar-label ebba', j.label ?? ''))
    : el(doc, 'div', 'glass', sprite(doc, 'icons', 'jar_grey', 'dusty', JAR_SCALE));
  const title = j.title === null ? [] : [el(doc, 'span', 'ach-title', j.title)];
  const item = el(doc, 'li', j.earned ? 'ach-jar earned' : 'ach-jar dusty', glass, ...title);
  item.setAttribute('aria-label', j.earned ? `${j.title ?? ''}: earned, labelled "${j.label ?? ''}"`
    : j.title === null ? 'A dusty jar, not yet earned' : `${j.title}: not yet earned`);
  return item;
}

export function drawShelf(doc: Document, jars: AchievementView[]): HTMLElement {
  if (jars.length === 0) return el(doc, 'p', 'ach-empty', 'The shelf is bare.');
  const shelf = el(doc, 'ul', 'ach-shelf', ...jars.map((j) => jar(doc, j)));
  shelf.setAttribute('aria-label', 'Jars');
  return shelf;
}
