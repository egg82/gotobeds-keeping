// The week strip: the seven days from today as the API's `week` has them. A day play lands on is a raised board, a day
// that passes is flat and dim, today carries the plaque's amber rule, and a deadline is amber on its day. The page names
// what the API says (the village's names, who is due) and works nothing out.
import type { WeekDayView } from '../../api';
import { capitalise, dayNumber } from '../facts';
import { el } from '../dom';
import { firstName } from '../source/rows';
import './strip.css';

function cell(doc: Document, d: WeekDayView, today: boolean): HTMLElement {
  const classes = ['day', d.played ? 'played' : 'passes', today ? 'today' : ''].filter((c) => c !== '').join(' ');
  const li = el(doc, 'li', classes, el(doc, 'b', 'wd', capitalise(d.day.weekday).slice(0, 3)), el(doc, 'span', 'dt', dayNumber(d.day)));
  for (const name of d.day.village_names) li.append(el(doc, 'span', 'what', name));
  if (d.lots.length > 0) {
    const lots = el(doc, 'span', 'lots', d.lots.join(', ').toLowerCase());
    lots.title = `The cart brings ${lots.textContent}`;
    li.append(lots);
  }
  for (const who of d.due) li.append(el(doc, 'span', 'due', `${firstName(who.name)} due`));
  const said = [today ? 'today' : '', d.played ? '' : 'no play'].filter((t) => t !== '');
  if (said.length > 0) li.append(el(doc, 'span', 'sr', said.join(', ')));
  li.dataset['day'] = String(d.day.day);
  return li;
}

export function drawStrip(doc: Document, week: WeekDayView[]): HTMLElement {
  const list = el(doc, 'ol', 'weekstrip', ...week.map((d, i) => cell(doc, d, i === 0)));
  list.setAttribute('aria-label', 'The week');
  return list;
}
