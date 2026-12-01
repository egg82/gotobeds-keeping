// The wall calendar as the mock-up's paper page: a square for each day the API names (today, the days a wait would pass
// or arrive on, the day each commission is due), in order, with what the calendar says of it. A commission's deadline is
// an amber pin on its day. The API has no rumours yet, so no square is drawn as one; a day it names nothing for is not
// drawn at all, and a jump between days is marked rather than filled in.
import type { DayView, LedgerView } from '../api';
import { dayFactsOf, type Counter, type DayFacts } from './facts';
import { el } from './dom';
import type { Option } from './time/waits';

export interface Square extends DayFacts {
  today: boolean;
  /** Events falling on the day, by name (the API's `events`). */
  events: string[];
  /** Commissions due that day: "Bryony Teale · Sleep tea". */
  pins: string[];
  /** Days the calendar names nothing for lie between this square and the one before. */
  afterGap: boolean;
}

/** One week's worth of squares at most. */
const SHOWN = 7;

function pinOf(entry: LedgerView): string {
  return entry.owes === null ? entry.villager.name : `${entry.villager.name} · ${entry.owes.name}`;
}

export function weekOf(counter: Counter, options: Option[]): Square[] {
  const named = new Map<number, DayView>();
  for (const day of options.flatMap((o) => [...o.preview.days, o.preview.arrives])) named.set(day.day, day);
  for (const entry of counter.ledger) named.set(entry.due.day, entry.due);
  named.delete(counter.day.number);
  const later = [...named.values()].filter((d) => d.day > counter.day.number).sort((a, b) => a.day - b.day);
  const today: Square = { ...counter.day, today: true, events: [], pins: [], afterGap: false };
  const squares = [today, ...later.map((d): Square => ({ ...dayFactsOf(d), today: false, events: d.events.map((e) => e.name), pins: [], afterGap: false }))];
  for (let i = 1; i < squares.length; i++) squares[i]!.afterGap = squares[i]!.number - squares[i - 1]!.number > 1;
  for (const entry of counter.ledger) squares.find((s) => s.number === entry.due.day)?.pins.push(pinOf(entry));
  return squares.slice(0, SHOWN);
}

function square(doc: Document, s: Square): HTMLElement {
  const li = el(doc, 'li', s.today ? 'leaf today' : 'leaf', el(doc, 'b', 'weekday', s.weekday), el(doc, 'span', 'date', s.today ? 'Today' : s.date));
  if (s.feast !== null) li.append(el(doc, 'span', 'feast', s.feast));
  for (const name of s.events) li.append(el(doc, 'span', 'event', name));
  if (s.moon !== null) li.append(el(doc, 'span', 'moon', s.moon));
  for (const pin of s.pins) li.append(el(doc, 'span', 'pin', pin));
  li.dataset['day'] = String(s.number);
  return li;
}

export function drawCalendar(doc: Document, counter: Counter, options: Option[]): HTMLElement {
  const list = el(doc, 'ol', 'week');
  list.setAttribute('aria-label', 'Calendar');
  for (const s of weekOf(counter, options)) {
    if (s.afterGap) list.append(el(doc, 'li', 'gap', '…'));
    list.append(square(doc, s));
  }
  return list;
}
