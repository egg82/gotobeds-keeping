// The visitor's parts of the counter (portrait, talk slip, the choices and the card beside them) drawn from what is being
// read, and swapped in place as the player goes on, so the rest of the room (the window's drifting fog, the candle)
// carries on undisturbed.
import { atEnd, cueOf, personOf, type Talk } from './talk';
import { drawChoices, drawWork, goOnSpec, offer, type Send } from './choices';
import { el } from '../dom';
import { drawSlip } from './slip';
import { drawPage } from './page';
import type { PageView } from '../../api';
import { dayText, type Counter } from '../facts';
import { drawGuideWords, makeGuide } from '../make/guide';
import { drawPortrait } from '../portrait';
import { traceLine } from '../../telemetry';
import { cueLine } from '../../sound/cue';
import { quietNow, stepAt, stepBox, stepOn, viaIntro, WALL, type Introducer } from '../../intro/intro';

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
  /** Opens the visit's diagnosis; `control` is "Look into it", so a table that will not come can shake it. */
  openCase(control: HTMLElement): void;
  /** Closes the account-book page, and the visit begins. */
  closePage(): void;
  /** Opens the wait the settled counter offers (the state's `offered_wait`). */
  openWait(): void;
  /** Ends the slot: "Go on" at a done slot's closing line. */
  endSlot(control: HTMLElement): void;
  /** Marks an introduction's step done, then carries on (intro/intro.ts). */
  introduce: Introducer;
  /** Clears what the last command's reply left on the slip, so a step waiting for a quiet moment can show. */
  clearTalk(): void;
}

/** What an introduction's step can light on the counter: every target but the back room's own. */
const ON_COUNTER = [WALL, 'wait_offer', 'open_mortar', 'open_shelves', 'go_on_slot', 'open_grimoire', 'open_calendar', 'open_window',
  'end_slot', 'to_back_room'];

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
  const quiet = ready && quietNow(counter, item, page !== null);
  const intros = quiet ? counter?.introductions ?? null : counter === null ? null : { ...counter.introductions, step: null };
  const wait = shown === null ? counter?.offeredWait ?? null : null;
  const openWait = viaIntro(intros, 'wait_offer', () => hands.openWait(), hands.introduce) ?? (() => hands.openWait());
  const offered = wait === null ? null
    : { ...offer('wait_offer', { event: wait.name, day: dayText(wait.preview.arrives) }, openWait), ...(stepAt(intros, 'wait_offer') === null ? {} : { lit: true as const }) };
  const goOn = ready && guide === null ? goOnSpec(shown) : null;
  const passes = goOn === null && counter !== null && shown === null && counter.slotDone;
  // A reply still on the slip while a step waits: "Go on" clears it, and the quiet moment, with its step, comes after.
  const waiting = ready && !quiet && shown === null && !passes && counter?.introductions.step != null;
  const finish = goOn !== null ? (control: HTMLElement) => hands.send(goOn.command.kind, goOn.command.payload, control)
    : passes ? viaIntro(intros, 'go_on_slot', hands.endSlot, hands.introduce) : waiting ? () => hands.clearTalk() : null;
  const step = quiet ? stepOn(intros, ON_COUNTER) : null;
  const choices = counter === null ? el(doc, 'div', 'choices')
    : guide !== null ? drawGuideWords(doc, guide.open, 'choices')
      : drawChoices(doc, counter.visit, ready, reading.message, hands.send, offered, hands.openCase);
  if (step !== null) choices.prepend(stepBox(doc, step, hands.introduce));
  return {
    portrait: drawPortrait(doc, item === undefined ? null : personOf(item), item === undefined ? null : cueOf(item.line)),
    slip: page !== null ? drawPage(doc, page, hands.closePage)
      : drawSlip(doc, reading.talk, reading.index, hands.advance, counter === null ? null : IDLE_LINE, finish,
        passes ? { action: 'go_on_slot', lit: stepAt(intros, 'go_on_slot') !== null } : undefined),
    work: drawWork(doc, shown, ready),
    choices,
  };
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
