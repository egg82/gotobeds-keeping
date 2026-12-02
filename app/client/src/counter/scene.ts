// The counter as a fixed viewpoint, in the mock-up's three bands: the wall (window and the day's label, the customer,
// the talk slot), the counter top as the work surface, and the drawer front as the edge shelf. `counter` is null before
// there is a save to draw from: the same room, with no facts.
import { sprite, type Kind } from './art';
import { el, inert } from './dom';
import { hoursText, type Counter } from './facts';
import { makeGuide, type MakeGuide } from './make/guide';
import { blankRow } from './make/labels';
import { drawStock } from './make/stock';
import { hasSourcing } from './source/rows';
import { drawLedger } from './talk/ledger';
import { atEnd } from './talk/talk';
import { drawParts, type Hands, type Parts, type Reading } from './talk/visitor';
import { hourOf, type Hour } from './room/hour';
import { skyOf } from './room/season';
import { drawWindow } from './window';
import { waterText } from './room/chalk';
import { assessorLines, drawSigns, nextChalkText, phoneShown, signsText } from './room/assessor';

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
  endSlot(): void;
  toTitle(): void;
  /** Goes through to the back room; offered at night only. */
  openBackRoom(): void;
}

/** The label under the window: the day (weekday, the village's name, the feast, the moon), the slot with its hours, the
 * water mark and the village's signs in words on a narrow screen, and the Assessor's news (room/assessor.ts). */
export function plaque(doc: Document, counter: Counter | null): HTMLElement {
  const box = el(doc, 'div', 'plaque');
  if (counter === null) return box;
  const { day, slot } = counter;
  const when = [day.weekday, ...day.villageNames].join(' · ');
  box.append(el(doc, 'b', 'when', when));
  if (day.feast !== null) box.append(el(doc, 'span', 'feast', day.feast));
  if (day.moon !== null) box.append(el(doc, 'span', 'moon', day.moon));
  box.append(el(doc, 'span', 'hours', `${slot.label} · ${hoursText(slot)}`));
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
  return box;
}

/** The slip over the choices. The slip's holder is a polite live region, so a screen reader hears each line as the
slip swaps it in, and not the buttons. */
function talk(doc: Document, slip: HTMLElement, choices: HTMLElement): HTMLElement {
  const say = el(doc, 'div', 'say', slip);
  say.setAttribute('aria-live', 'polite');
  return el(doc, 'div', 'talk', say, choices);
}

/** The window, and under it, beside the church door's chalk, the village's signs (wide screens; the day strip has them on
 * a narrow one). */
export function winSlot(doc: Document, counter: Counter | null): HTMLElement {
  const slot = el(doc, 'div', 'win-slot', drawWindow(doc, hourOf(counter?.slot ?? null), skyOf(counter?.day ?? null),
    { chalk: counter?.chalk ?? null, figure: counter?.figure ?? null }));
  const signs = drawSigns(doc, counter?.assessor ?? null);
  if (signs !== null) slot.append(signs);
  return slot;
}

function topBand(doc: Document, counter: Counter | null, parts: Parts, actions: Actions): HTMLElement {
  const wall = el(doc, 'div', 'band-top region wall');
  wall.append(
    winSlot(doc, counter),
    plaque(doc, counter),
    drawLedger(doc, counter?.ledger ?? [], actions.send),
    parts.portrait,
    talk(doc, parts.slip, parts.choices),
  );
  return wall;
}

export function candle(doc: Document, hour: Hour): HTMLElement {
  const flame = el(doc, 'span', `sprite candle ${hour.candle}`);
  flame.setAttribute('role', 'img');
  flame.setAttribute('aria-label', 'Candle');
  return el(doc, 'div', 'candle-slot', el(doc, 'span', 'glow'), flame);
}

/** The mortar opens its sheet while something can be made, or to say the recipe book is away; otherwise it is inert. Making's guided
 * First lights it as the one control that acts. */
function mortar(doc: Document, counter: Counter | null, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const parts = [sprite(doc, 'icons', 'mortar', 'icon grade', 'var(--su)'), el(doc, 'span', '', 'Mortar')];
  if (counter === null || (counter.recipes.length === 0 && counter.assessor?.book_back == null)) return inert(doc, 'obj tool', ...parts);
  const button = el(doc, 'button', guide === null ? 'obj tool live' : 'obj tool live target', ...parts);
  button.type = 'button';
  button.addEventListener('click', () => actions.openMortar());
  return button;
}

/** The herb basket opens the supplies sheet while anything comes now (the afternoon's, or a forager at the counter);
 * otherwise, and while a guided First runs, it is inert. */
function supplies(doc: Document, counter: Counter | null, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const parts = [sprite(doc, 'icons', 'myrtle', 'icon grade', 'var(--su)'), el(doc, 'span', '', 'Supplies')];
  if (counter === null || guide !== null || !hasSourcing(counter.sourcing)) return inert(doc, 'obj tool', ...parts);
  const button = el(doc, 'button', 'obj tool live', ...parts);
  button.type = 'button';
  button.addEventListener('click', () => actions.openSupplies());
  return button;
}

/** The jar on the counter opens the arranging shelves while there are any; while a guided First runs it is inert. */
function shelves(doc: Document, counter: Counter | null, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const parts = [sprite(doc, 'icons', 'jar_flask_gold', 'icon grade', 'var(--su)'), el(doc, 'span', '', 'Shelves')];
  if (counter === null || guide !== null || counter.shelves.length === 0) return inert(doc, 'obj tool', ...parts);
  const button = el(doc, 'button', 'obj tool live', ...parts);
  button.type = 'button';
  button.addEventListener('click', () => actions.openShelves());
  return button;
}

function surface(doc: Document, counter: Counter | null, parts: Parts, actions: Actions, guide: MakeGuide | null): HTMLElement {
  const top = el(doc, 'div', 'surface region planks');
  if (counter !== null) top.append(...blankRow(doc, counter.blanks), drawStock(doc, counter.stock));
  top.append(parts.work, el(doc, 'span', 'spacer'));
  top.append(shelves(doc, counter, actions, guide), supplies(doc, counter, actions, guide), mortar(doc, counter, actions, guide),
    candle(doc, hourOf(counter?.slot ?? null)));
  return top;
}

/** The door is the one tall sprite on the shelf: half the icons' scale, still a whole number, so it fits the button. */
const SHELF_SCALE: Record<string, string> = { door: 'max(1, round(down, calc(var(--su) / 2), 1))' };

export function shelfButton(doc: Document, kind: Kind, art: string, label: string, onTap: ((b: HTMLElement) => void) | null): HTMLElement {
  const icon = sprite(doc, kind, art, 'icon grade', SHELF_SCALE[art] ?? 'var(--su)');
  const button = onTap === null ? inert(doc, 'obj', icon, el(doc, 'span', '', label)) : el(doc, 'button', 'obj', icon, el(doc, 'span', '', label));
  if (onTap !== null) {
    button.type = 'button';
    button.addEventListener('click', () => onTap(button));
  }
  return button;
}

/** Ends the slot: always there once there is a counter, and it asks before it does. */
export function endButton(doc: Document, counter: Counter | null, endSlot: () => void): HTMLElement {
  const button = counter === null
    ? shelfButton(doc, 'icons', 'taper', 'End slot', null)
    : shelfButton(doc, 'icons', 'taper', `End ${counter.slot.label.toLowerCase()}`, () => endSlot());
  button.classList.add('end');
  return button;
}

/** The edge shelf. While a guided First runs, every shelf control is inert: only the lit one acts. */
function shelf(doc: Document, counter: Counter | null, actions: Actions, guided: boolean): HTMLElement {
  const bar = el(doc, 'nav', 'shelf region front');
  bar.setAttribute('aria-label', 'Edge shelf');
  const live = (act: () => void) => (guided ? null : act);
  const end = guided ? shelfButton(doc, 'icons', 'taper', `End ${counter?.slot.label.toLowerCase() ?? 'slot'}`, null) : endButton(doc, counter, () => actions.endSlot());
  end.classList.add('end');
  bar.append(
    shelfButton(doc, 'icons', 'book', 'Grimoire', counter === null ? null : live(() => actions.openGrimoire())),
    shelfButton(doc, 'icons', 'calendar', 'Calendar', live(() => actions.openCalendar())),
    shelfButton(doc, 'props', 'cord_icon', 'Cords', null),
    shelfButton(doc, 'props', 'window_frame', 'Window', counter === null ? null : live(() => actions.openWindow())),
    el(doc, 'span', 'spacer'),
    end,
    shelfButton(doc, 'icons', 'lantern', 'Menu', live(() => actions.toTitle())),
    shelfButton(doc, 'props', 'door', 'Back room', counter?.slot.id === 'night' ? live(() => actions.openBackRoom()) : null),
  );
  return bar;
}

export function drawCounter(doc: Document, counter: Counter | null, reading: Reading, actions: Actions): HTMLElement {
  const parts = drawParts(doc, counter, reading, actions);
  const guide = makeGuide(counter, atEnd(reading.talk, reading.index));
  const room = el(doc, 'div', 'counter');
  room.append(topBand(doc, counter, parts, actions), surface(doc, counter, parts, actions, guide),
    shelf(doc, counter, actions, guide !== null));
  return room;
}
