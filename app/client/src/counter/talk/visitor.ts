// The visitor's parts of the counter (portrait, talk slip, the choices and the card beside them) drawn from what is being
// read, and swapped in place as the player goes on, so the rest of the room (the window's drifting fog, the candle)
// carries on undisturbed.
import { atEnd, cueOf, personOf, type Talk } from './talk';
import { drawChoices, drawWork, type Send } from './choices';
import { el } from '../dom';
import { drawSlip } from './slip';
import type { Counter } from '../facts';
import { drawPortrait } from '../portrait';

const IDLE_LINE = 'No one is at the counter.';

/** What the player is reading now: the talk, how far in, and the shop's line if the last command was refused. */
export interface Reading {
  talk: Talk;
  index: number;
  message: string | null;
}

export interface Hands {
  advance(): void;
  send: Send;
  /** Opens the visit's diagnosis; `control` is the slot that was tapped, so a table that will not come can shake it. */
  openCase(control: HTMLElement): void;
}

export interface Parts {
  portrait: HTMLElement;
  slip: HTMLElement;
  work: HTMLElement;
  choices: HTMLElement;
}

export function drawParts(doc: Document, counter: Counter | null, reading: Reading, hands: Hands): Parts {
  const item = reading.talk.items[reading.index];
  const ready = counter !== null && atEnd(reading.talk, reading.index);
  const shown = counter?.visit ?? null;
  return {
    portrait: drawPortrait(doc, item === undefined ? null : personOf(item), item === undefined ? null : cueOf(item.line)),
    slip: drawSlip(doc, reading.talk, reading.index, hands.advance, counter === null ? null : IDLE_LINE),
    work: drawWork(doc, shown, ready, hands.openCase),
    choices: counter === null ? el(doc, 'div', 'choices') : drawChoices(doc, counter.visit, ready, reading.message, hands.send),
  };
}

/** Puts keyboard focus back on the control that carries the player on: the next-line button, else the first choice. */
export function refocus(room: HTMLElement): void {
  room.querySelector<HTMLElement>('.slip .go, .choices .choice')?.focus();
}

/** Swaps freshly drawn parts into a drawn room, each in the place of its predecessor. Focus follows if it was in the room. */
export function refresh(room: HTMLElement, parts: Parts): void {
  const focused = room.contains(room.ownerDocument.activeElement);
  room.querySelector('.portrait')?.replaceWith(parts.portrait);
  room.querySelector('.slip')?.replaceWith(parts.slip);
  room.querySelector('.case-slot')?.replaceWith(parts.work);
  room.querySelector('.choices')?.replaceWith(parts.choices);
  if (focused) refocus(room);
}
