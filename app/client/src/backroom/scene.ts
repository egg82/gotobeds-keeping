// The back room as a fixed viewpoint, in the counter's three bands (counter/scene.ts): the wall with the window, the
// day's label, the years spent and the keepings; the brewing table with the night's work; the shelf. The mock-up's
// "The back room": the same room as the counter, graded darker.
import type { LineView } from '../api';
import { el } from '../counter/dom';
import { figureEl, priceEl } from '../counter/figure';
import type { Counter } from '../counter/facts';
import { hourOf } from '../counter/room/hour';
import { candle, endButton, introducedButton, plaque, shelfBar, shelfButton, winSlot } from '../counter/scene';
import { mark, stepBox, stepOn, viaIntro, type Introducer } from '../intro/intro';
import { actionButton, decision, region, type ActionId } from '../actions/vocabulary';
import type { Kind } from '../counter/art';
import type { BackRoom, CallFacts, ForgetFacts, ReleaseFacts, RenewFacts, WorkFacts } from './facts';
import { drawWall } from './wall';

export interface RoomActions {
  /** Lays the threading surface for one piece of night work, the releasing surface for an owed releasing, the bottle
   * surface for an owed calling back, or the hearth for an owed forgetting, over the room. */
  openWork(work: WorkFacts | ReleaseFacts | CallFacts | ForgetFacts, control: HTMLElement): void;
  /** Opens the ring's screen for a releasing that plays in one tap: no surface, nothing to choose but to do it. */
  unthreadNow(work: ReleaseFacts, control: HTMLElement): void;
  /** Opens the screen of a slack ring on the wall, where it is renewed: no threading. */
  renew(renew: RenewFacts, control: HTMLElement): void;
  /** Stays up the night: another night's hours for tomorrow's morning. */
  stayUp(control: HTMLElement): void;
  openCalendar(): void;
  openWindow(): void;
  openGrimoire(): void;
  /** The account's jar shelf, across all its saves. */
  openJars(): void;
  endSlot(control: HTMLElement): void;
  toCounter(): void;
  /** Marks an introduction's step done, then carries on (intro/intro.ts). */
  introduce: Introducer;
}

/** What an introduction's step can light in the back room. */
const ON_BACK = ['stay_up', 'open_grimoire', 'open_calendar', 'open_window', 'end_slot'];

function topBand(doc: Document, counter: Counter, room: BackRoom, actions: RoomActions): HTMLElement {
  const years = el(doc, 'p', 'years', figureEl(doc, room.years));
  years.setAttribute('aria-label', `The workings so far: ${room.years.say}`);
  const wall = el(doc, 'div', 'band-top region wall');
  const column = el(doc, 'div', 'wall-col', drawWall(doc, room.rings, (renew, control) => actions.renew(renew, control)),
    choices(doc, counter, room, actions));
  wall.append(winSlot(doc, counter), plaque(doc, counter), years, column);
  return wall;
}

/** One piece of night work as a slip on the table, with what it costs; it opens its surface while the rules allow. */
function workSlip(doc: Document, work: WorkFacts | ReleaseFacts | CallFacts | ForgetFacts, actions: RoomActions): HTMLElement {
  const note = !('kind' in work) ? '' : work.kind === 'release' ? work.later : work.kind === 'forget' ? work.short : '';
  const later = note !== '' ? [el(doc, 'span', 'k', note)] : [];
  const parts = [el(doc, 'span', 'k', [work.who, work.due].filter((s) => s !== '').join(' · ')), priceEl(doc, work.price), ...later];
  const fill = { name: work.title, visit: work.visit };
  if (!work.workable) return actionButton(doc, 'open_work', fill, 'obj case-slot work-slip', null, ...parts);
  const slip = actionButton(doc, 'open_work', fill, 'obj case-slot diagnosis-slot work-slip', (b) => actions.openWork(work, b), ...parts);
  slip.dataset['visit'] = work.visit;
  return slip;
}

/** A releasing with nothing to decide, opened from the choices row on its ring's screen, with the slip's price and note. */
function unthreadNow(doc: Document, work: ReleaseFacts, actions: RoomActions): HTMLElement {
  const parts = [el(doc, 'span', 'k', [work.who, work.due].filter((s) => s !== '').join(' · ')), priceEl(doc, work.price),
    ...(work.later === '' ? [] : [el(doc, 'span', 'k', work.later)])];
  const button = actionButton(doc, 'unthread_now', { name: work.title, visit: work.visit }, 'obj choice unthread-now',
    work.workable ? (b) => actions.unthreadNow(work, b) : null, ...parts);
  button.dataset['visit'] = work.visit;
  return button;
}

/** The back room's choices row: each releasing that plays in one tap, and staying up, which spends time (the front
 * room's wait, at night). Each price is said on its control, and staying up asks once. */
function choices(doc: Document, counter: Counter, room: BackRoom, actions: RoomActions): HTMLElement {
  const row = decision(region(el(doc, 'div', 'choices'), 'choices'));
  const intros = counter.introductions;
  const step = stepOn(intros, ON_BACK);
  if (step !== null) row.append(stepBox(doc, step, actions.introduce));
  row.append(...room.releases.filter((r) => r.oneTap).map((r) => unthreadNow(doc, r, actions)));
  const stay = room.stayUp;
  if (stay === null) return row;
  const parts = [priceEl(doc, stay.price), ...(stay.later === '' ? [] : [el(doc, 'span', 'k', stay.later)])];
  const tap = viaIntro(intros, 'stay_up', stay.workable ? (b) => actions.stayUp(b) : null, actions.introduce);
  row.append(mark(actionButton(doc, 'stay_up', {}, 'obj choice stay-up', tap, ...parts), intros, 'stay_up'));
  return row;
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
  const table = region(el(doc, 'div', 'surface region planks'), 'surface');
  const releases = room.releases.filter((r) => !r.oneTap);
  table.append(...[...room.work, ...releases, ...room.callings, ...room.forgettings].map((w) => workSlip(doc, w, actions)),
    ...said(doc, lines), el(doc, 'span', 'spacer'),
    candle(doc, hourOf(counter.slot)));
  return table;
}

function shelf(doc: Document, counter: Counter, actions: RoomActions, glint: boolean): HTMLElement {
  const bar = shelfBar(doc);
  const back = shelfButton(doc, 'props', 'door', 'to_counter', () => actions.toCounter());
  back.classList.add('door-back');
  const via = (art: [Kind, string], id: ActionId, act: () => void) => introducedButton(doc, counter, art, id, act, actions.introduce);
  bar.append(
    via(['icons', 'book'], 'open_grimoire', () => actions.openGrimoire()),
    via(['icons', 'calendar'], 'open_calendar', () => actions.openCalendar()),
    via(['props', 'window_frame'], 'open_window', () => actions.openWindow()),
    jarButton(doc, actions, glint),
    el(doc, 'span', 'spacer'),
    endButton(doc, counter, (b) => actions.endSlot(b), actions.introduce),
    back,
  );
  return bar;
}

/** The jar shelf's button; while a jar lit since the shelf was last opened is unseen, it glints, a still frame. */
function jarButton(doc: Document, actions: RoomActions, glint: boolean): HTMLElement {
  const button = shelfButton(doc, 'icons', 'jar_gold', 'open_jars', () => actions.openJars());
  if (glint) {
    button.classList.add('glint');
    button.setAttribute('aria-label', 'Jar shelf: a jar newly lit');
  }
  return button;
}

export function drawBackRoom(doc: Document, counter: Counter, room: BackRoom, lines: LineView[], actions: RoomActions,
  glint = false): HTMLElement {
  const scene = el(doc, 'div', 'counter back');
  scene.dataset['slot'] = counter.slot.id;
  scene.append(topBand(doc, counter, room, actions), surface(doc, counter, room, lines, actions), shelf(doc, counter, actions, glint));
  return scene;
}
