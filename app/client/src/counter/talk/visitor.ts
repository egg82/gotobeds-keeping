// The visitor's parts of the counter (portrait, talk slip, the choices and the card beside them) drawn from what is being
// read, and swapped in place as the player goes on, so the rest of the room (the window's drifting fog, the candle)
// carries on undisturbed.
import { atEnd, cueOf, personOf, type Talk } from './talk';
import { drawChoices, drawWork, goOnSpec, idleSpec, type Send } from './choices';
import { el } from '../dom';
import { drawSlip } from './slip';
import { drawPage } from './page';
import type { PageView } from '../../api';
import { dayText, type Counter } from '../facts';
import { drawGuideWords, makeGuide } from '../make/guide';
import { drawPortrait } from '../portrait';
import { traceLine } from '../../telemetry';
import { cueLine } from '../../sound/cue';

const IDLE_LINE = 'No one is at the counter.';

/** What the player is reading now: the talk, how far in, the shop's line if the last command was refused, and the
 * account-book page open in the talk slot before the visit begins (null once closed, or for someone already met). */
export interface Reading {
  talk: Talk;
  index: number;
  message: string | null;
  page: PageView | null;
}

export interface Hands {
  advance(): void;
  send: Send;
  /** Opens the visit's diagnosis; `control` is the slot that was tapped, so a table that will not come can shake it. */
  openCase(control: HTMLElement): void;
  /** Closes the account-book page, and the visit begins. */
  closePage(): void;
  /** Opens the wait the scene at the counter offers (the state's `offered_wait`). */
  openWait(): void;
  /** Opens the confirmation of the last-hour sit, which ends the slot (the state's `idle`). */
  sitOut(): void;
}

export interface Parts {
  portrait: HTMLElement;
  slip: HTMLElement;
  work: HTMLElement;
  choices: HTMLElement;
}

export function drawParts(doc: Document, counter: Counter | null, reading: Reading, hands: Hands): Parts {
  const item = reading.talk.items[reading.index];
  traceLine(item?.line.id ?? null);
  if (item !== undefined) cueLine(doc, item.line, cueOf(item.line));
  const page = reading.page;
  const ready = counter !== null && page === null && atEnd(reading.talk, reading.index);
  const shown = counter?.visit ?? null;
  const guide = makeGuide(counter, ready);
  const offer = counter?.offeredWait == null ? null
    : { label: `${waitLabel(counter.offeredWait.name)}: ${dayText(counter.offeredWait.preview.arrives)}`, open: hands.openWait };
  const goOn = ready && guide === null ? goOnSpec(shown, offer !== null) : null;
  const finish = goOn === null ? null : (control: HTMLElement) => hands.send(goOn.command.kind, goOn.command.payload, control);
  return {
    portrait: drawPortrait(doc, item === undefined ? null : personOf(item), item === undefined ? null : cueOf(item.line)),
    slip: page !== null ? drawPage(doc, page, hands.closePage)
      : drawSlip(doc, reading.talk, reading.index, hands.advance, counter === null ? null : IDLE_LINE, finish),
    work: drawWork(doc, shown, ready, hands.openCase),
    choices: counter === null ? el(doc, 'div', 'choices')
      : guide !== null ? drawGuideWords(doc, guide.open, 'choices')
        : drawChoices(doc, counter.visit, ready, reading.message, hands.send, offer, counter.idle === null ? null : idleSpec(counter.idle, counter.slot.label, hands.sitOut), hands.openCase),
  };
}

/** "Wait for the carter": an event's name, its leading article lowered to sit mid-sentence. */
export function waitLabel(name: string): string {
  return `Wait for ${name.replace(/^The /, 'the ')}`;
}

/** Puts keyboard focus back on the control that carries the player on: the next-line button, else the guide's lit
 * control, else the first choice. */
export function refocus(room: HTMLElement): void {
  room.querySelector<HTMLElement>('.slip .go, .obj.target, .choices .choice')?.focus();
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
