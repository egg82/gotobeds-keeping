// The back room as a fixed viewpoint, split as the counter is (counter/scene.ts): the room (the wall with the window and
// the rings on the beam, and the table under it) beside the ledger column (the day's label, the years spent, the night's
// work and the choices), and the shelf under both. The mock-up's "The back room": the same room as the counter, graded
// darker.
import type { LineView } from '../api';
import { el } from '../counter/dom';
import { figureEl, priceEl } from '../counter/figure';
import type { Counter } from '../counter/facts';
import { hourOf } from '../counter/room/hour';
import { candle, endButton, introducedButton, plaque, shelfBar, shelfButton, winSlot } from '../counter/scene';
import { mark, stepBox, stepOn, viaIntro, type Introducer } from '../intro/intro';
import { actionButton, decision, region, type ActionId } from '../actions/vocabulary';
import type { Kind } from '../counter/art';
import type { BackRoom, CallFacts, ForgetFacts, ReleaseFacts, RenewFacts, RingFacts, WorkFacts } from './facts';
import { drawWall } from './wall';
import type { LetGoAsk } from '../counter/time/let-it-go';
import { drawBackFurniture, drawTableThings } from './furniture';
import './furniture.css';

export interface RoomActions {
  /** Lays the threading surface for one piece of night work, the releasing surface for an owed releasing, the bottle
   * surface for an owed calling back, or the hearth for an owed forgetting, over the room. */
  openWork(work: WorkFacts | ReleaseFacts | CallFacts | ForgetFacts, control: HTMLElement): void;
  /** Opens the ring's screen for a releasing that plays in one tap: no surface, nothing to choose but to do it. */
  unthreadNow(work: ReleaseFacts, control: HTMLElement): void;
  /** Opens the screen of a slack ring on the wall, where it is renewed: no threading. */
  renew(renew: RenewFacts, control: HTMLElement): void;
  /** Asks before a lapsed working's stay is let go (`counter/time/let-it-go.ts`). */
  letItGo(ask: LetGoAsk, control: HTMLElement): void;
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

/** The room's wall: the window, and the rings on the beam with nothing over them; a ring the night's work lists chooses
 * its slip in `ledger`. */
function topBand(doc: Document, counter: Counter, room: BackRoom, actions: RoomActions, ledger: HTMLElement): HTMLElement {
  return el(doc, 'div', 'band-top region wall', drawBackFurniture(doc, counter.dressing), winSlot(doc, counter),
    drawWall(doc, room.rings, (renew, control) => actions.renew(renew, control), (ring) => chooseSlip(ledger, ring)));
}

/** Outlines the night slip of `ring` among the ledger's slips, and brings it into view; null clears the outline. */
function chooseSlip(ledger: HTMLElement, ring: string | null): void {
  for (const slip of ledger.querySelectorAll<HTMLElement>('.work-slip')) {
    const chosen = ring !== null && slip.dataset['ring'] === ring;
    slip.classList.toggle('chosen', chosen);
    if (chosen) slip.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
  }
}

/** The ledger column: the day's label, the years spent, the night's work as slips with what the last working said, and
 * the choices row. */
function ledgerColumn(doc: Document, counter: Counter, room: BackRoom, lines: LineView[], actions: RoomActions): HTMLElement {
  const years = el(doc, 'p', 'years', figureEl(doc, room.years));
  years.setAttribute('aria-label', `The workings so far: ${room.years.say}`);
  return el(doc, 'div', 'ledger-col region wall', plaque(doc, counter), years, slips(doc, room, lines, actions),
    choices(doc, counter, room, actions));
}

/** The reason a greyed card gives, on the card; nothing when there is none. */
function whyNote(doc: Document, why: string | null): HTMLElement[] {
  return why === null ? [] : [el(doc, 'span', 'k why', why)];
}

/** One piece of night work as a slip on the table, with what it costs; it opens its surface while the rules allow. */
function workSlip(doc: Document, work: WorkFacts | ReleaseFacts | CallFacts | ForgetFacts, actions: RoomActions): HTMLElement {
  const notes = !('kind' in work) ? [] : work.kind === 'release' ? [work.later] : work.kind === 'forget' ? work.short : [];
  const later = [...notes.filter((n) => n !== '').map((n) => el(doc, 'span', 'k', n)), ...whyNote(doc, work.why)];
  const parts = [el(doc, 'span', 'k', [work.who, work.due].filter((s) => s !== '').join(' · ')), priceEl(doc, work.price), ...later];
  const fill = { name: 'kind' in work && work.kind === 'release' ? work.button : work.title, visit: work.visit };
  if (!work.workable) return actionButton(doc, 'open_work', fill, 'obj case-slot work-slip', null, ...parts);
  const slip = actionButton(doc, 'open_work', fill, 'obj case-slot diagnosis-slot work-slip', (b) => actions.openWork(work, b), ...parts);
  slip.dataset['visit'] = work.visit;
  return slip;
}

/** A slack ring the night's work lists, as a slip with the wall's Renew label and price; it opens the ring's screen. */
function renewSlip(doc: Document, ring: RingFacts, renew: RenewFacts, actions: RoomActions): HTMLElement {
  const parts = [el(doc, 'span', 'k', `${renew.who} · ${renew.due}`), ...(renew.givesWay === null ? [] : [el(doc, 'span', 'k', renew.givesWay)]),
    priceEl(doc, renew.price)];
  const tap = renew.workable ? (b: HTMLElement) => actions.renew(renew, b) : null;
  const look = renew.workable ? 'obj case-slot diagnosis-slot work-slip' : 'obj case-slot work-slip';
  const slip = actionButton(doc, 'renew_slip', { ring: renew.ring, name: ring.name }, look, tap, ...parts);
  slip.dataset['ring'] = renew.ring;
  return slip;
}

/** The button under a lapsed calling's slip that lets it go, which ends its stay; nothing for a working still owed. */
function letGoNote(doc: Document, work: CallFacts, actions: RoomActions): HTMLElement[] {
  const ask = work.letGo;
  if (ask === null || work.leftWithYou === null) return [];
  const button = actionButton(doc, 'let_it_go_slip', { visit: work.visit, who: ask.first, left: work.leftWithYou }, 'obj hand quiet', (b) => actions.letItGo(ask, b));
  return [decision(region(el(doc, 'div', 'stay-note', button), 'wall'))];
}

/** A releasing with nothing to decide, opened from the choices row on its ring's screen, with the slip's price and note. */
function unthreadNow(doc: Document, work: ReleaseFacts, actions: RoomActions): HTMLElement {
  const parts = [el(doc, 'span', 'k', [work.who, work.due].filter((s) => s !== '').join(' · ')), priceEl(doc, work.price),
    ...(work.later === '' ? [] : [el(doc, 'span', 'k', work.later)]), ...whyNote(doc, work.why)];
  const button = actionButton(doc, 'unthread_now', { name: work.button, visit: work.visit }, 'obj choice unthread-now',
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
  const parts = [priceEl(doc, stay.price), ...(stay.later === '' ? [] : [el(doc, 'span', 'k', stay.later)]), ...whyNote(doc, stay.why)];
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

/** The night's work as slips, and what the last working said. The slips stay work-surface controls in the ledger
 * (docs/decisions/principles.md, "One action, one word, one place"). */
function slips(doc: Document, room: BackRoom, lines: LineView[], actions: RoomActions): HTMLElement {
  const releases = room.releases.filter((r) => !r.oneTap);
  return region(el(doc, 'div', 'slips',
    ...[...room.work, ...releases].map((w) => workSlip(doc, w, actions)),
    ...room.callings.flatMap((w) => [workSlip(doc, w, actions), ...letGoNote(doc, w, actions)]),
    ...room.forgettings.map((w) => workSlip(doc, w, actions)),
    ...room.rings.flatMap((r) => (r.renew?.night === true ? [renewSlip(doc, r, r.renew, actions)] : [])),
    ...said(doc, lines)), 'surface');
}

/** The table under the rings, its candle lit. */
function surface(doc: Document, counter: Counter): HTMLElement {
  return region(el(doc, 'div', 'surface region planks', drawTableThings(doc, counter.dressing), el(doc, 'span', 'spacer'), candle(doc, hourOf(counter.slot))), 'surface');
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
  const ledger = ledgerColumn(doc, counter, room, lines, actions);
  scene.append(topBand(doc, counter, room, actions, ledger), surface(doc, counter), ledger, shelf(doc, counter, actions, glint));
  return scene;
}
