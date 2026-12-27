// The counter as a fixed viewpoint, as the room and the ledger: the room (the wall with the window and the stove, and the
// counter top as the work surface) beside the ledger column that holds every word, and the drawer front as the edge shelf
// under both. `counter` is null before there is a save to draw from: the same room, with no facts.
import { sprite, type Kind } from './art';
import { el } from './dom';
import { FIRST_SLOT_LABEL, hoursFigure, landingFill, type Counter } from './facts';
import { figureEl } from './figure';
import { makeGuide, type MakeGuide } from './make/guide';
import { blankRow } from './make/labels';
import { drawStock } from './make/stock';
import { hasSourcing } from './source/rows';
import { drawLapsed } from './talk/lapsed-note';
import { drawLedger, offeredMakes } from './talk/ledger';
import type { LetGoAsk } from './time/let-it-go';
import { drawStrip } from './time/strip';
import { atEnd } from './talk/talk';
import { drawParts, type Hands, type Parts, type Reading } from './talk/visitor';
import { backRoomByDayText, heldText, suppliesByDayText } from './talk/choices';
import { hourOf, type Hour } from './room/hour';
import { skyOf } from './room/season';
import { drawWindow } from './window/window';
import { drawCounterThings, drawFurniture } from './room/furniture';
import { pieceAt } from './room/dressing';
import { waterText } from './room/chalk';
import { endCardEl } from './room/endcard';
import { assessorLines, drawSigns, nextChalkText, phoneShown, signsText } from './room/assessor';
import { decision, iconButton, labelOf, region, type ActionId, type Fill } from '../actions/vocabulary';
import { END_DONE, greyedAt, mark, quietNow, stepAt, viaIntro, WALL, type Tap } from '../intro/intro';

export interface Actions extends Hands {
  openCalendar(): void;
  /** Opens the window as its own sheet: the causeway, larger. */
  openWindow(): void;
  /** Opens the arranging shelves; moving a jar costs nothing and sends nothing. */
  openShelves(): void;
  /** Opens the grimoire; reading it costs nothing. */
  openGrimoire(): void;
  /** Opens the mortar's sheet of what can be made now. */
  openMortar(): void;
  /** Opens the sheet of supplies that come now. */
  openSupplies(): void;
  /** Ends the slot, asking first only when ending lets something go. */
  endSlot(control: HTMLElement): void;
  /** Asks before a commission is let go now (`time/let-it-go.ts`). */
  letItGo(ask: LetGoAsk, control: HTMLElement): void;
  toTitle(): void;
  /** Goes through to the back room; offered at night only. */
  openBackRoom(): void;
  /** Says `line` in the choices row, as a refused tap's line is; nothing is sent. */
  say(line: string): void;
}

/** The label under the window: the day (weekday, the village's name, the feast, the moon), the slot with its hours, the
 * water mark and the village's signs in words on a narrow screen, the Assessor's news (room/assessor.ts), and the line that
 * sees the last day for work coming (`week_coming`). The counter's
 * week strip carries the weekday and the village's name in today's cell (`dated` false), so its plaque keeps the rest. */
export function plaque(doc: Document, counter: Counter | null, dated = true): HTMLElement {
  const box = el(doc, 'div', 'plaque');
  if (counter === null) return box;
  const { day, slot } = counter;
  if (dated) box.append(el(doc, 'b', 'when', [day.weekday, ...day.villageNames].join(' · ')));
  if (day.feast !== null) box.append(el(doc, 'span', 'feast', day.feast));
  if (day.moon !== null) box.append(el(doc, 'span', 'moon', day.moon));
  const left = hoursFigure(slot);
  box.append(el(doc, 'span', 'hours', ...(left === null ? [`${slot.label} · Closed`] : [`${slot.label} · `, figureEl(doc, left)])));
  const chalked = nextChalkText(counter.assessor);
  const water = counter.chalk === null ? null : waterText(counter.chalk, chalked);
  if (water !== null) box.append(el(doc, 'span', 'water', water));
  const signs = signsText(counter.assessor);
  if (signs !== null) box.append(el(doc, 'span', 'sign', signs));
  if (counter.assessor !== null) {
    const lines = assessorLines(counter.assessor, day.number);
    const phone = phoneShown(lines, water !== null && chalked !== null);
    box.append(...lines.map((l, i) => el(doc, 'span', phone[i] ? 'law' : 'law wide-only', l.text)));
  }
  if (counter.week_coming !== null) box.append(el(doc, 'span', 'law coming', counter.week_coming));
  return box;
}

/** The slip over the choices. The slip's holder is a polite live region, so a screen reader hears each line as the
slip swaps it in, and not the buttons. */
function talk(doc: Document, slip: HTMLElement, choices: HTMLElement): HTMLElement {
  const say = el(doc, 'div', 'say', slip);
  say.setAttribute('aria-live', 'polite');
  return decision(el(doc, 'div', 'talk', say, choices));
}

/** The window, and under it, beside the church door's chalk, the village's signs (wide screens; the day strip has them on
 * a narrow one). */
export function winSlot(doc: Document, counter: Counter | null): HTMLElement {
  const slot = el(doc, 'div', 'win-slot', drawWindow(doc, hourOf(counter?.slot ?? null), skyOf(counter?.day ?? null),
    { chalk: counter?.chalk ?? null, figures: counter?.figures ?? [] }, pieceAt(counter?.dressing ?? null, 'window.sill', null)));
  const signs = drawSigns(doc, counter?.assessor ?? null);
  if (signs !== null) slot.append(signs);
  return slot;
}

/** The notes on the wall, lit while the step about them is the one now. */
function wallNotes(doc: Document, counter: Counter | null, actions: Actions): HTMLElement {
  const notes = drawLedger(doc, counter?.ledger ?? [], actions.send, counter?.wants ?? [], counter?.day.number ?? 0, counter?.slot ?? null,
    offeredMakes(counter?.recipes ?? []), (ask, control) => actions.letItGo(ask, control), counter?.blanks.forgotEbba ?? false);
  notes.prepend(...(counter?.lapsed ?? []).map((entry) => drawLapsed(doc, entry)));
  if (stepAt(counter?.introductions ?? null, WALL) !== null) notes.classList.add('target');
  return notes;
}

/** The room's wall: the stove and the window, with nothing over them. */
function topBand(doc: Document, counter: Counter | null): HTMLElement {
  return el(doc, 'div', 'band-top region wall', drawFurniture(doc, stove(doc), counter?.dressing ?? null), winSlot(doc, counter));
}

/** The ledger column, which holds every word: the week strip, the day's label, the customer's face in the hatch, the talk and the
 * notes. */
function ledgerColumn(doc: Document, counter: Counter | null, parts: Parts, actions: Actions): HTMLElement {
  // Once play is over the end card is the column's only word: no day plaque forecasting a visit, no face, no talk, no notes.
  if (counter?.endCard != null) return el(doc, 'div', 'ledger-col region wall', endCardEl(doc, counter.endCard));
  return el(doc, 'div', 'ledger-col region wall', ...(counter === null ? [] : [drawStrip(doc, counter.week, counter.week_cart)]), plaque(doc, counter, false), parts.portrait, talk(doc, parts.slip, parts.choices),
    wallNotes(doc, counter, actions));
}

export function candle(doc: Document, hour: Hour): HTMLElement {
  const flame = el(doc, 'span', `sprite candle ${hour.candle}`);
  flame.setAttribute('role', 'img');
  flame.setAttribute('aria-label', 'Candle');
  return el(doc, 'div', 'candle-slot', el(doc, 'span', 'glow'), flame);
}

/** The iron stove against the back wall, its coals glowing: the one the shop's lines light, open and burn things in. */
function stove(doc: Document): HTMLElement {
  const coals = el(doc, 'span', 'stove');
  coals.setAttribute('role', 'img');
  coals.setAttribute('aria-label', 'Stove');
  return coals;
}

/** The mortar opens its sheet while any recipe is listed, made now or stood down for the hours or the stock (its card
 * says why), or to say the recipe book is away; otherwise it is inert. Making's guided
 * First lights it as the one control that acts. */
function mortar(doc: Document, counter: Counter | null, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const icon = [sprite(doc, 'icons', 'mortar', 'icon grade', 'var(--su)')];
  const intros = counter?.introductions ?? null;
  if (counter === null || (counter.recipes.length === 0 && counter.assessor?.book_back == null)) {
    // Lit by a step while nothing can be made (making is for the daytime): the tap only marks the step done.
    const tap = stepAt(intros, 'open_mortar') === null ? null : viaIntro(intros, 'open_mortar', () => undefined, actions.introduce);
    return mark(iconButton(doc, 'open_mortar', {}, tap === null ? 'obj tool' : 'obj tool live', tap, icon), intros, 'open_mortar');
  }
  const tap = viaIntro(intros, 'open_mortar', () => actions.openMortar(), actions.introduce);
  return mark(iconButton(doc, 'open_mortar', {}, guide === null ? 'obj tool live' : 'obj tool live target', tap, icon), intros, 'open_mortar');
}

/** The herb basket opens the supplies sheet while anything comes now (the afternoon's, or a forager at the counter);
 * otherwise it is inert, saying why (the afternoon's herb bed always comes, so a dimmed basket is never in an open afternoon),
 * and wordless while a guided First runs or once an ending is fixed (nothing comes in any slot then, and the line would be untrue). While the cart's lots are in it glows, as a lit control does: the
 * slip says the cart is in and the basket is where it is bought from. */
function supplies(doc: Document, counter: Counter | null, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const icon = [sprite(doc, 'icons', 'myrtle', 'icon grade', 'var(--su)')];
  const live = counter !== null && guide === null && hasSourcing(counter.sourcing);
  const cart = live && counter.sourcing.some((s) => s.lot && !s.bought);
  const button = iconButton(doc, 'open_supplies', {}, cart ? 'obj tool live target' : live ? 'obj tool live' : 'obj tool', live ? () => actions.openSupplies() : null, icon);
  return counter === null || guide !== null || live || counter.endingFixed ? button : standDown(button, 'open_supplies', suppliesByDayText(), actions.say);
}

/** The jar on the counter opens the arranging shelves while there are any; while a guided First runs it is inert. */
function shelves(doc: Document, counter: Counter | null, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const icon = [sprite(doc, 'icons', 'jar_flask_gold', 'icon grade', 'var(--su)')];
  const live = counter !== null && guide === null && counter.shelves.length > 0;
  const intros = counter?.introductions ?? null;
  const tap = viaIntro(intros, 'open_shelves', live ? () => actions.openShelves() : null, actions.introduce);
  return mark(iconButton(doc, 'open_shelves', {}, live ? 'obj tool live' : 'obj tool', tap, icon), intros, 'open_shelves');
}

function surface(doc: Document, counter: Counter | null, parts: Parts, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const top = region(el(doc, 'div', 'surface region planks'), 'surface');
  top.append(drawCounterThings(doc, counter?.dressing ?? null));
  if (counter !== null) top.append(drawStock(doc, counter.stock));
  top.append(parts.work, el(doc, 'span', 'spacer'));
  if (counter !== null) top.append(...blankRow(doc, counter.blanks, actions.say));
  top.append(shelves(doc, counter, actions, guide), supplies(doc, counter, actions, guide), mortar(doc, counter, actions, guide),
    candle(doc, hourOf(counter?.slot ?? null)));
  return top;
}

/** The door is the one tall sprite on the shelf: half the icons' scale, still a whole number, so it fits the button. */
const SHELF_SCALE: Record<string, string> = { door: 'max(1, round(down, calc(var(--su) / 2), 1))' };

export function shelfButton(doc: Document, kind: Kind, art: string, id: ActionId, onTap: ((b: HTMLElement) => void) | null, fill: Fill = {}): HTMLElement {
  return iconButton(doc, id, fill, 'obj', onTap, [sprite(doc, kind, art, 'icon grade', SHELF_SCALE[art] ?? 'var(--su)')]);
}

/** A shelf control as the introductions leave it: greyed or lit, its tap introducing it first (intro/intro.ts). */
export function introducedButton(doc: Document, counter: Counter | null, art: [Kind, string], id: ActionId, act: Tap | null,
  introduce: Actions['introduce'], fill: Fill = {}): HTMLElement {
  const intros = counter?.introductions ?? null;
  return mark(shelfButton(doc, art[0], art[1], id, viaIntro(intros, id, act, introduce), fill), intros, id);
}

/** Ends the slot: always there once there is a counter, asking first when ending lets something go; inert with `endSlot`
 * null. */
export function endButton(doc: Document, counter: Counter | null, endSlot: ((control: HTMLElement) => void) | null,
  introduce: Actions['introduce']): HTMLElement {
  const slot = { slot: counter?.slot.label ?? FIRST_SLOT_LABEL, ...landingFill(counter) };
  const button = introducedButton(doc, counter, ['icons', 'taper'], 'end_slot', counter === null ? null : endSlot, introduce, slot);
  button.classList.add('end');
  return button;
}

/** End while the slot is done, the one way past it: lit while the step about the slot passing is up (`END_DONE`), its
 * tap passing that step as it ends the slot; otherwise End as ever. */
function endDone(doc: Document, counter: Counter, endSlot: Tap, introduce: Actions['introduce']): HTMLElement {
  const step = stepAt(counter.introductions, END_DONE);
  if (step === null) return endButton(doc, counter, endSlot, introduce);
  const button = shelfButton(doc, 'icons', 'taper', 'end_slot', (b) => introduce(step.id, null, () => endSlot(b)), { slot: counter.slot.label, ...landingFill(counter) });
  button.classList.add('end', 'target');
  return button;
}

/** The edge shelf's nav, marked as the bar region. */
export function shelfBar(doc: Document): HTMLElement {
  const bar = region(el(doc, 'nav', 'shelf region front'), 'bar');
  bar.setAttribute('aria-label', 'Around the shop');
  return bar;
}

/** An inert control stood down with its reason: the name ends with `why`, and a tap says it in the shop's line. */
function standDown(button: HTMLElement, id: ActionId, why: string, say: Actions['say']): HTMLElement {
  const fill = button.dataset['fill'] === undefined ? {} : (JSON.parse(button.dataset['fill']) as Fill);
  button.setAttribute('aria-label', `${labelOf(id, fill)}, ${why}`);
  button.addEventListener('click', () => say(why));
  return button;
}

/** End as `endButton` draws it; held with `why`, it stands down. */
function heldEnd(doc: Document, counter: Counter | null, endSlot: ((control: HTMLElement) => void) | null, actions: Actions,
  why: string | null): HTMLElement {
  const button = endButton(doc, counter, endSlot, actions.introduce);
  return why === null ? button : standDown(button, 'end_slot', why, actions.say);
}

/** The Back room's door: it opens at night. By day, before its introduction, a tap says the greyed line (viaIntro) and
 * opens nothing; once introduced it stands down as End does, unless a guided First has every control inert already. */
function backRoomDoor(counter: Counter | null, actions: Actions, guided: boolean,
  via: (id: ActionId, act: Tap | null) => HTMLElement): HTMLElement {
  if (counter === null || guided) return via('to_back_room', null);
  if (counter.slot.id === 'night') return via('to_back_room', () => actions.openBackRoom());
  if (greyedAt(counter.introductions, 'to_back_room') !== null) return via('to_back_room', () => undefined);
  return standDown(via('to_back_room', null), 'to_back_room', backRoomByDayText(), actions.say);
}

/** The edge shelf. While a guided First runs, every shelf control but Menu is inert: only the lit one acts. End is the
 * only control that passes the slot, done or not (`endDone`). Menu is never greyed or inert: the server keeps the
 * place, so leaving mid-First comes back to it. */
function shelf(doc: Document, counter: Counter | null, actions: Actions, guided: boolean): HTMLElement {
  const bar = shelfBar(doc);
  const live = (act: () => void) => (guided ? null : act);
  const shown = (act: () => void) => (counter === null ? null : live(act));
  const held = counter?.visit?.guided === true ? heldText(counter.visit) : null;
  const via = (art: [Kind, string], id: ActionId, act: Tap | null) => introducedButton(doc, counter, art, id, act, actions.introduce);
  bar.append(
    via(['icons', 'book'], 'open_grimoire', shown(() => actions.openGrimoire())),
    via(['icons', 'calendar'], 'open_calendar', shown(() => actions.openCalendar())),
    via(['props', 'window_frame'], 'open_window', shown(() => actions.openWindow())),
    el(doc, 'span', 'spacer'),
    // Every command is refused once play is over, so End is not drawn: no slot passing, no date after the last day.
    ...(counter?.endCard != null ? [] : [counter?.slotDone === true && !guided ? endDone(doc, counter, (b) => actions.endSlot(b), actions.introduce)
      : heldEnd(doc, counter, guided || held !== null ? null : (b) => actions.endSlot(b), actions, held)]),
    shelfButton(doc, 'icons', 'lantern', 'menu', () => actions.toTitle()),
    backRoomDoor(counter, actions, guided, (id, act) => via(['props', 'door'], id, act)),
  );
  return bar;
}

export function drawCounter(doc: Document, counter: Counter | null, reading: Reading, actions: Actions): HTMLElement {
  const parts = drawParts(doc, counter, reading, actions);
  const read = atEnd(reading.talk, reading.index);
  const guide = makeGuide(counter, read);
  // An introduction's step lights its control only in a quiet moment, when its line is up (intro/intro.ts, `quietNow`).
  const quiet = read && quietNow(counter, reading.talk.items[reading.index]);
  const lit = counter === null || quiet ? counter : { ...counter, introductions: { ...counter.introductions, step: null } };
  const room = el(doc, 'div', 'counter');
  room.dataset['slot'] = counter?.slot.id ?? '';
  room.append(parts.scene, topBand(doc, lit), surface(doc, lit, parts, actions, guide), ledgerColumn(doc, lit, parts, actions),
    shelf(doc, lit, actions, guide !== null));
  return room;
}
