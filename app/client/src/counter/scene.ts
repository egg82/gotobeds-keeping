// The counter as a fixed viewpoint: the wall (window, customer, calendar), the counter top, and the edge shelf with
// the door to the back room. `counter` is null before there is a save to draw from: the same room, with no facts.
import { drawCalendar } from './calendar';
import { el } from './dom';
import { artVars, sprite } from './art';
import { hoursText, type Counter } from './facts';
import { drawPortrait } from './portrait';
import { drawWindow } from './window';

const FURNITURE = 'max(1, var(--u) - 1)';
const CANDLE: Record<string, string> = { morning: 'candle_0', afternoon: 'candle_1', night: 'candle_3' };

function plaque(doc: Document, counter: Counter | null): HTMLElement {
  const box = el(doc, 'div', 'plaque');
  if (counter === null) return box;
  box.append(el(doc, 'b', 'slot', counter.slot.label), el(doc, 'span', 'hours', hoursText(counter.slot)));
  return box;
}

function topBand(doc: Document, counter: Counter | null): HTMLElement {
  const wall = el(doc, 'div', 'band-top region wall');
  const windowSlot = el(doc, 'div', 'win-slot', drawWindow(doc, counter?.slot.id ?? null), plaque(doc, counter));
  const right = el(doc, 'div', 'wall-right', drawCalendar(doc, counter), el(doc, 'div', 'talk'));
  const furniture = el(doc, 'div', 'furniture', sprite(doc, 'props', 'bookcase', 'grade', FURNITURE), sprite(doc, 'props', 'herb_cabinet', 'grade', FURNITURE));
  wall.append(furniture, windowSlot, drawPortrait(doc, counter?.visitor ?? null), right);
  return wall;
}

function candle(doc: Document, slotId: string | null): HTMLElement {
  const flame = el(doc, 'span', `sprite candle ${CANDLE[slotId ?? ''] ?? 'candle_0'}`);
  flame.setAttribute('role', 'img');
  flame.setAttribute('aria-label', 'Candle');
  return el(doc, 'div', 'candle-slot', el(doc, 'span', 'glow'), flame);
}

function surface(doc: Document, counter: Counter | null): HTMLElement {
  const top = el(doc, 'div', 'surface region planks');
  top.append(sprite(doc, 'props', 'bottles_brown', 'grade'), sprite(doc, 'props', 'mug', 'grade'), el(doc, 'span', 'spacer'), candle(doc, counter?.slot.id ?? null));
  return top;
}

function door(doc: Document): HTMLElement {
  const button = el(doc, 'button', 'door idle', sprite(doc, 'props', 'door', 'grade', 'var(--su)'), el(doc, 'span', 'door-label', 'Back room'));
  button.type = 'button';
  button.setAttribute('aria-disabled', 'true');
  button.addEventListener('click', () => {
    button.classList.remove('refused');
    void button.offsetWidth;
    button.classList.add('refused');
  });
  return button;
}

function shelf(doc: Document): HTMLElement {
  return el(doc, 'nav', 'shelf region front', el(doc, 'span', 'spacer'), door(doc));
}

export function drawCounter(doc: Document, counter: Counter | null): HTMLElement {
  const room = el(doc, 'div', 'counter');
  for (const [name, value] of Object.entries(artVars())) room.style.setProperty(name, value);
  room.append(topBand(doc, counter), surface(doc, counter), shelf(doc));
  return room;
}
