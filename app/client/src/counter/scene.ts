// The counter as a fixed viewpoint, in the mock-up's three bands: the wall (window and the day's label, the customer,
// the talk slot), the counter top as the work surface, and the drawer front as the edge shelf. `counter` is null before
// there is a save to draw from: the same room, with no facts.
import { artVars, sprite, type Kind } from './art';
import { el } from './dom';
import { hoursText, type Counter } from './facts';
import { drawPortrait } from './portrait';
import { drawWindow } from './window';

export interface Actions {
  openCalendar(): void;
}

const CANDLE: Record<string, string> = { morning: 'candle_0', afternoon: 'candle_1', night: 'candle_3' };

/** The label under the window: the day (weekday, the village's name, the feast, the moon) and the slot with its hours. */
function plaque(doc: Document, counter: Counter | null): HTMLElement {
  const box = el(doc, 'div', 'plaque');
  if (counter === null) return box;
  const { day, slot } = counter;
  const when = [day.weekday, ...day.villageNames].join(' · ');
  box.append(el(doc, 'b', 'when', when));
  if (day.feast !== null) box.append(el(doc, 'span', 'feast', day.feast));
  if (day.moon !== null) box.append(el(doc, 'span', 'moon', day.moon));
  box.append(el(doc, 'span', 'hours', `${slot.label} · ${hoursText(slot)}`));
  return box;
}

function topBand(doc: Document, counter: Counter | null): HTMLElement {
  const wall = el(doc, 'div', 'band-top region wall');
  wall.append(
    el(doc, 'div', 'win-slot', drawWindow(doc, counter?.slot.id ?? null)),
    plaque(doc, counter),
    drawPortrait(doc, counter?.visitor ?? null),
    el(doc, 'div', 'talk', el(doc, 'div', 'slip empty')),
  );
  return wall;
}

function candle(doc: Document, slotId: string | null): HTMLElement {
  const flame = el(doc, 'span', `sprite candle ${CANDLE[slotId ?? ''] ?? 'candle_0'}`);
  flame.setAttribute('role', 'img');
  flame.setAttribute('aria-label', 'Candle');
  return el(doc, 'div', 'candle-slot', el(doc, 'span', 'glow'), flame);
}

/** A tap on something the shop cannot do yet: it shakes, and says nothing. */
function refuse(button: HTMLElement): void {
  button.classList.remove('refused');
  void button.offsetWidth;
  button.classList.add('refused');
}

function inert(doc: Document, className: string, ...children: Node[]): HTMLButtonElement {
  const button = el(doc, 'button', className, ...children);
  button.type = 'button';
  button.setAttribute('aria-disabled', 'true');
  button.addEventListener('click', () => refuse(button));
  return button;
}

function surface(doc: Document, counter: Counter | null): HTMLElement {
  const top = el(doc, 'div', 'surface region planks');
  const mortar = inert(doc, 'obj tool', sprite(doc, 'icons', 'mortar', 'icon grade', 'var(--su)'), el(doc, 'span', '', 'Mortar'));
  top.append(
    el(doc, 'span', 'spacer'),
    el(doc, 'div', 'case-slot'),
    mortar,
    candle(doc, counter?.slot.id ?? null),
  );
  return top;
}

function shelfButton(doc: Document, kind: Kind, art: string, label: string, onTap: ((b: HTMLElement) => void) | null): HTMLElement {
  const icon = sprite(doc, kind, art, 'icon grade', 'var(--su)');
  const button = onTap === null ? inert(doc, 'obj', icon, el(doc, 'span', '', label)) : el(doc, 'button', 'obj', icon, el(doc, 'span', '', label));
  if (onTap !== null) {
    button.type = 'button';
    button.addEventListener('click', () => onTap(button));
  }
  return button;
}

function shelf(doc: Document, actions: Actions): HTMLElement {
  const bar = el(doc, 'nav', 'shelf region front');
  bar.setAttribute('aria-label', 'Edge shelf');
  bar.append(
    shelfButton(doc, 'icons', 'book', 'Grimoire', null),
    shelfButton(doc, 'icons', 'calendar', 'Calendar', () => actions.openCalendar()),
    shelfButton(doc, 'props', 'cord_icon', 'Cords', null),
    shelfButton(doc, 'props', 'window_frame', 'Window', null),
    el(doc, 'span', 'spacer'),
    shelfButton(doc, 'props', 'door', 'Back room', null),
  );
  return bar;
}

export function drawCounter(doc: Document, counter: Counter | null, actions: Actions): HTMLElement {
  const room = el(doc, 'div', 'counter');
  for (const [name, value] of Object.entries(artVars())) room.style.setProperty(name, value);
  room.append(topBand(doc, counter), surface(doc, counter), shelf(doc, actions));
  return room;
}
