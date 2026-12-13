// The week strip: the seven days from today as the API's `week` has them. A day play lands on is a raised board, a day
// that passes is flat and dim, today carries the plaque's amber rule, and a deadline is amber on its day, as is the last day
// for work (`last_day`, named by its feast); a day holding a story event the player knows of names its feast and the event. The page names what the API says (the village's names, who and which ring is
// due, the cart line under it) and works nothing out.
import type { WeekDayView } from '../../api';
import { capitalise, dayNumber } from '../facts';
import { el } from '../dom';
import { firstName } from '../source/rows';
import './strip.css';

function cell(doc: Document, d: WeekDayView, today: boolean): HTMLElement {
  const classes = ['day', d.played ? 'played' : 'passes', today ? 'today' : ''].filter((c) => c !== '').join(' ');
  const li = el(doc, 'li', classes, el(doc, 'b', 'wd', capitalise(d.day.weekday).slice(0, 3)), el(doc, 'span', 'dt', dayNumber(d.day)));
  for (const name of d.day.village_names) li.append(el(doc, 'span', 'what', name));
  if (d.last_day && d.day.feast !== null) li.append(el(doc, 'span', 'what last', d.day.feast.name));
  if (d.event !== null && d.day.feast !== null) li.append(el(doc, 'span', 'what', d.day.feast.name), el(doc, 'span', 'what', d.event));
  for (const who of d.due) li.append(el(doc, 'span', 'due', `${firstName(who.name)} due`));
  for (const ring of d.rings) li.append(el(doc, 'span', 'due', `${ring} due`));
  const said = [today ? 'today' : '', d.played ? '' : 'passes by'].filter((t) => t !== '');
  if (said.length > 0) li.append(el(doc, 'span', 'sr', said.join(', ')));
  li.dataset['day'] = String(d.day.day);
  return li;
}

export function drawStrip(doc: Document, week: WeekDayView[], cart: string | null): HTMLElement {
  const list = el(doc, 'ol', 'weekstrip', ...week.map((d, i) => cell(doc, d, i === 0)));
  list.setAttribute('aria-label', 'The week');
  return el(doc, 'div', 'weekbox', list, ...(cart === null ? [] : [el(doc, 'p', 'weekcart', cart)]));
}
