// The back room as a fixed viewpoint, in the counter's three bands (counter/scene.ts): the wall with the window, the
// day's label, the years spent and the keepings; the brewing table with the night's work; the shelf. The mock-up's
// "The back room": the same room as the counter, graded darker.
import type { LineView } from '../api';
import { el, inert } from '../counter/dom';
import type { Counter } from '../counter/facts';
import { hourOf } from '../counter/room/hour';
import { candle, endButton, plaque, shelfButton, winSlot } from '../counter/scene';
import type { BackRoom, CallFacts, ForgetFacts, ReleaseFacts, RenewFacts, StayUpFacts, WorkFacts } from './facts';
import { drawWall } from './wall';

export interface RoomActions {
  /** Lays the threading surface for one piece of night work or a slack ring's renewal, or the releasing surface for an
   * owed releasing, the bottle surface for an owed calling back, or the hearth for an owed forgetting, over the room. */
  openWork(work: WorkFacts | RenewFacts | ReleaseFacts | CallFacts | ForgetFacts, control: HTMLElement): void;
  /** Stays up the night: another night's hours for tomorrow's morning. */
  stayUp(control: HTMLElement): void;
  openCalendar(): void;
  openWindow(): void;
  openGrimoire(): void;
  /** The account's jar shelf, across all its saves. */
  openJars(): void;
  endSlot(): void;
  toCounter(): void;
}

function topBand(doc: Document, counter: Counter, room: BackRoom, actions: RoomActions): HTMLElement {
  const years = el(doc, 'p', 'years', room.years);
  years.setAttribute('aria-label', `The workings so far: ${room.years}`);
  const wall = el(doc, 'div', 'band-top region wall');
  wall.append(winSlot(doc, counter), plaque(doc, counter), years,
    drawWall(doc, room.rings, (renew, control) => actions.openWork(renew, control)));
  return wall;
}

/** One piece of night work as a slip on the table, with what it costs; it opens its surface while the rules allow. */
function workSlip(doc: Document, work: WorkFacts | ReleaseFacts | CallFacts | ForgetFacts, actions: RoomActions): HTMLElement {
  const note = !('kind' in work) ? '' : work.kind === 'release' ? work.later : work.kind === 'forget' ? work.short : '';
  const later = note !== '' ? [el(doc, 'span', 'k', note)] : [];
  const parts = [el(doc, 'b', '', work.title), el(doc, 'span', 'k', [work.who, work.due].filter((s) => s !== '').join(' · ')),
    el(doc, 'span', 'price', work.price), ...later];
  if (!work.workable) return inert(doc, 'obj case-slot work-slip', ...parts);
  const slip = el(doc, 'button', 'obj case-slot diagnosis-slot work-slip', ...parts);
  slip.type = 'button';
  slip.dataset['visit'] = work.visit;
  slip.addEventListener('click', () => actions.openWork(work, slip));
  return slip;
}

/** Staying up, a slip on the table beside the work: its price is said on it, and it asks once. */
function stayUpSlip(doc: Document, stay: StayUpFacts, actions: RoomActions): HTMLElement {
  const parts = [el(doc, 'b', '', stay.title), el(doc, 'span', 'price', stay.price), ...(stay.later === '' ? [] : [el(doc, 'span', 'k', stay.later)])];
  if (!stay.workable) return inert(doc, 'obj case-slot work-slip stay-up', ...parts);
  const slip = el(doc, 'button', 'obj case-slot diagnosis-slot work-slip stay-up', ...parts);
  slip.type = 'button';
  slip.addEventListener('click', () => actions.stayUp(slip));
  return slip;
}

/** What the last working said, read on the table, in the shop's voice or the visitor's. */
function said(doc: Document, lines: LineView[]): HTMLElement[] {
  if (lines.length === 0) return [];
  const words = lines.map((line) => el(doc, 'p', 'line', line.spans.map((s) => s.text).join('')));
  const narration = lines.every((l) => l.speaker.kind === 'shop');
  const slip = el(doc, 'div', narration ? 'slip said narration' : 'slip said', ...words);
  slip.setAttribute('role', 'status');
  return [slip];
}

function surface(doc: Document, counter: Counter, room: BackRoom, lines: LineView[], actions: RoomActions): HTMLElement {
  const table = el(doc, 'div', 'surface region planks');
  if (room.marsh) table.append(el(doc, 'p', 'notice marsh', 'You walked into the marsh.'));
  table.append(...[...room.work, ...room.releases, ...room.callings, ...room.forgettings].map((w) => workSlip(doc, w, actions)),
    ...(room.stayUp === null ? [] : [stayUpSlip(doc, room.stayUp, actions)]), ...said(doc, lines), el(doc, 'span', 'spacer'),
    candle(doc, hourOf(counter.slot)));
  return table;
}

function shelf(doc: Document, counter: Counter, actions: RoomActions, glint: boolean): HTMLElement {
  const bar = el(doc, 'nav', 'shelf region front');
  bar.setAttribute('aria-label', 'Edge shelf');
  const back = shelfButton(doc, 'props', 'door', 'Counter', () => actions.toCounter());
  back.classList.add('door-back');
  bar.append(
    shelfButton(doc, 'icons', 'book', 'Grimoire', () => actions.openGrimoire()),
    shelfButton(doc, 'icons', 'calendar', 'Calendar', () => actions.openCalendar()),
    shelfButton(doc, 'props', 'window_frame', 'Window', () => actions.openWindow()),
    jarButton(doc, actions, glint),
    el(doc, 'span', 'spacer'),
    endButton(doc, counter, () => actions.endSlot()),
    back,
  );
  return bar;
}

/** The jar shelf's button; while a jar lit since the shelf was last opened is unseen, it glints, a still frame. */
function jarButton(doc: Document, actions: RoomActions, glint: boolean): HTMLElement {
  const button = shelfButton(doc, 'icons', 'jar_gold', 'Jar shelf', () => actions.openJars());
  if (glint) {
    button.classList.add('glint');
    button.setAttribute('aria-label', 'Jar shelf: a jar newly lit');
  }
  return button;
}

export function drawBackRoom(doc: Document, counter: Counter, room: BackRoom, lines: LineView[], actions: RoomActions,
  glint = false): HTMLElement {
  const scene = el(doc, 'div', 'counter back');
  scene.append(topBand(doc, counter, room, actions), surface(doc, counter, room, lines, actions), shelf(doc, counter, actions, glint));
  return scene;
}
