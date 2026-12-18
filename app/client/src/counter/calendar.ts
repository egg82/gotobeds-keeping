// The wall calendar as the mock-up's paper page (section 5): one square per day of the API's week. Today and the next
// two days stand upright with what arrives and who is expected; the four after are rumour, in italics on dashed
// squares, with only what is said of them. A commission's deadline is an amber pin on its day, and one past the week
// follows after a marked gap. Until the week loads, today and the days the waits and the ledger name are drawn alone.
import type { ArrivalView, DayView, LedgerView, PersonView, RumourDayView, ScheduleView, SupplyDayView } from '../api';
import { sprite } from './art';
import { dayFactsOf, type Counter, type DayFacts } from './facts';
import { el } from './dom';
import type { Option } from './time/waits';

/** Someone the API expects at the counter that day, and what they bring when they come to trade. */
export interface Who {
  name: string;
  portrait: string | null;
  brings: string[];
}

/** A calendar event's goods, or what a forager was asked for, on a certain day, and whose owed work they can supply. */
export interface Goods {
  text: string;
  icon: string | null;
  wantedBy: string[];
}

/** A rumour as told, never a promise; it stays on its day once the day turns certain, under the certain facts. */
export interface Said {
  text: string;
  icon: string | null;
  /** The speaker's full name; null for a line the shop tells, which is drawn with no name and no label (none is today). */
  by: string | null;
}

export interface Square extends DayFacts {
  today: boolean;
  /** "certain": the API's certain days; "rumour": its rumoured days; "named": a later day only a deadline or wait names. */
  kind: 'certain' | 'rumour' | 'named';
  /** Events falling on the day, by name, other than those whose goods are listed. */
  events: string[];
  goods: Goods[];
  who: Who[];
  said: Said[];
  /** Commissions due that day: "Bryony Teale · Sleep tea". */
  pins: string[];
  /** Days nothing is drawn for lie between this square and the one before. */
  afterGap: boolean;
  /** The shopkeeper walks into the marsh at this day's dawn; the days after it bring nothing and expect no one. */
  walk: boolean;
}

/** One week's worth of squares at most, before the week loads. */
const SHOWN = 7;

function pinOf(entry: LedgerView): string {
  return entry.owes === null ? entry.villager.name : `${entry.villager.name} · ${entry.owes.name}`;
}

function names(items: { name: string }[]): string[] {
  return items.map((i) => i.name.toLowerCase());
}

function blank(day: DayView, kind: Square['kind'], today: boolean): Square {
  return { ...dayFactsOf(day), today, kind, events: day.events.map((e) => e.name), goods: [], who: [], said: [], pins: [], afterGap: false, walk: false };
}

function whoOf(people: PersonView[], arrivals: ArrivalView[]): Who[] {
  return people.map((p) => ({
    name: p.name, portrait: p.portrait,
    brings: arrivals.filter((a) => a.who?.id === p.id).flatMap((a) => names(a.ingredients)),
  }));
}

function saidOf(rumours: RumourDayView['rumours']): Said[] {
  return rumours.map((r) => ({ text: r.line.spans.map((s) => s.text).join(''), icon: r.icon, by: r.line.speaker.name }));
}

function certainSquare(d: SupplyDayView, today: number): Square {
  const square = blank(d.day, 'certain', d.day.day === today);
  const brought = d.arrivals.filter((a) => a.by !== 'visit');
  square.events = d.day.events.filter((e) => !brought.some((a) => a.by === 'event' && a.ref === e.id)).map((e) => e.name);
  square.goods = brought.map((a) => ({
    text: `${a.by === 'forage' ? `${a.who?.called ?? a.name}'s basket` : a.name}: ${names(a.ingredients).join(', ')}`, icon: a.ingredients[0]?.icon ?? null, wantedBy: a.wanted_by.map((p) => p.name),
  }));
  square.who = whoOf(d.expected, d.arrivals);
  square.said = saidOf(d.rumours);
  square.walk = d.walk;
  return square;
}

function rumourSquare(d: RumourDayView): Square {
  const square = blank(d.day, 'rumour', false);
  square.said = saidOf(d.rumours);
  square.who = whoOf(d.expected, []);
  return square;
}

function marked(squares: Square[], ledger: LedgerView[]): Square[] {
  for (let i = 1; i < squares.length; i++) squares[i]!.afterGap = squares[i]!.number - squares[i - 1]!.number > 1;
  for (const entry of ledger) squares.find((s) => s.number === entry.due.day)?.pins.push(pinOf(entry));
  return squares;
}

function loading(counter: Counter, options: Option[]): Square[] {
  const named = new Map<number, DayView>();
  for (const day of options.flatMap((o) => [o.arrives])) named.set(day.day, day);
  for (const entry of counter.ledger) named.set(entry.due.day, entry.due);
  named.delete(counter.day.number);
  const later = [...named.values()].filter((d) => d.day > counter.day.number).sort((a, b) => a.day - b.day);
  const today: Square = { ...counter.day, today: true, kind: 'certain', events: [], goods: [], who: [], said: [], pins: [], afterGap: false, walk: false };
  return marked([today, ...later.map((d) => blank(d, 'named', false))], counter.ledger).slice(0, SHOWN);
}

/** Deadlines are composed here from the ledger, not served with the days: none is drawn on the walk's day or after it,
 * nor a square past the week for one. */
function pastTheWalk(squares: Square[]): Square[] {
  const at = squares.findIndex((s) => s.walk);
  if (at < 0) return squares;
  const kept = squares.filter((s, i) => i <= at || s.kind !== 'named');
  for (const s of kept.slice(at)) s.pins = [];
  return kept;
}

/** The squares to draw: the API's week, then any deadline past it; before the week loads, the days already named. */
export function weekOf(counter: Counter, options: Option[], schedule: ScheduleView | null = null): Square[] {
  if (schedule === null) return loading(counter, options);
  const week = [...schedule.certain.map((d) => certainSquare(d, counter.day.number)), ...schedule.rumoured.map(rumourSquare)];
  const last = week[week.length - 1]?.number ?? counter.day.number;
  const later = new Map(counter.ledger.filter((e) => e.due.day > last).map((e) => [e.due.day, e.due]));
  const after = [...later.values()].sort((a, b) => a.day - b.day).map((d) => blank(d, 'named', false));
  return pastTheWalk(marked([...week, ...after], counter.ledger));
}

const FACE_SCALE = 'max(1, round(down, calc(var(--iu) / 2), 1))';

function icon(doc: Document, id: string | null): Node[] {
  return id === null ? [] : [sprite(doc, 'icons', id, 'icon grade', 'var(--iu)')];
}

function whoLine(doc: Document, who: Who): HTMLElement {
  const face = who.portrait === null ? [] : [sprite(doc, 'faces', who.portrait, 'face', FACE_SCALE)];
  const words = who.brings.length === 0 ? who.name : `${who.name} brings ${who.brings.join(', ')}`;
  return el(doc, 'span', 'who', ...face, el(doc, 'span', '', words));
}

function goodsLine(doc: Document, goods: Goods): HTMLElement {
  const line = el(doc, 'span', 'goods', ...icon(doc, goods.icon), el(doc, 'span', '', goods.text));
  if (goods.wantedBy.length > 0) line.append(el(doc, 'span', 'wanted', `for ${goods.wantedBy.join(', ')}`));
  return line;
}

/** A rumour under the day's rule, naming who told it: the speaker's own face is never on the day it speaks of. */
function told(doc: Document, said: Said): HTMLElement {
  const by = said.by === null ? [] : [el(doc, 'span', 'by', `${said.by} says`)];
  return el(doc, 'span', 'said', ...by, ...icon(doc, said.icon), el(doc, 'i', '', said.text));
}

function square(doc: Document, s: Square, ending: boolean): HTMLElement {
  const classes = ['leaf', s.today ? 'today' : '', s.kind === 'rumour' ? 'rumour' : ''].filter((c) => c !== '').join(' ');
  const li = el(doc, 'li', classes, el(doc, 'b', 'weekday', s.weekday), el(doc, 'span', 'date', s.today ? 'Today' : s.date));
  if (s.walk) li.append(el(doc, 'span', 'event walk', 'You walk into the marsh.'));
  if (s.feast !== null) li.append(el(doc, 'span', 'feast', s.feast));
  for (const name of s.events) li.append(el(doc, 'span', 'event', name));
  for (const goods of s.goods) li.append(goodsLine(doc, goods));
  for (const who of s.who) li.append(whoLine(doc, who));
  if (s.said.length > 0) li.append(el(doc, 'span', 'heard', ...s.said.map((said) => told(doc, said))));
  if (s.kind === 'rumour' && s.said.length === 0 && !ending) li.append(el(doc, 'span', 'said', el(doc, 'i', '', 'Nothing heard')));
  if (s.moon !== null) li.append(el(doc, 'span', 'moon', s.moon));
  for (const pin of s.pins) li.append(el(doc, 'span', 'pin', pin));
  li.dataset['day'] = String(s.number);
  return li;
}

function key(doc: Document, deadline: boolean): HTMLElement {
  const chips = [el(doc, 'span', '', el(doc, 'b', '', 'Certain'), ' upright'), el(doc, 'i', '', 'Rumour in italics')];
  if (deadline) chips.push(el(doc, 'span', 'pin', 'deadline'));
  return el(doc, 'p', 'cal-key', ...chips);
}

export function drawCalendar(doc: Document, counter: Counter, options: Option[], schedule: ScheduleView | null = null): HTMLElement {
  const list = el(doc, 'ol', 'week');
  list.setAttribute('aria-label', 'Calendar');
  const squares = weekOf(counter, options, schedule);
  for (const s of squares) {
    if (s.afterGap) list.append(el(doc, 'li', 'gap', '…'));
    list.append(square(doc, s, counter.endingFixed));
  }
  return el(doc, 'div', 'cal', key(doc, squares.some((s) => s.pins.length > 0)), list);
}
