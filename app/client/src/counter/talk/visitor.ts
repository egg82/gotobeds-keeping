// The visitor's parts of the counter (the picture the line names, portrait, talk slip, the choices and the card beside
// them) drawn from what is being read, and swapped in place as the player goes on, so the rest of the room (the window's drifting fog, the candle)
// carries on undisturbed.
import { atEnd, cueOf, personOf, type Talk } from './talk';
import { drawChoices, drawWork, goOnSpec, offer, type Send } from './choices';
import { el } from '../dom';
import { drawSlip } from './slip';
import type { LineView } from '../../api';
import { drawBackdrop, fitBackdrop, takeOver } from '../backdrop';
import { landsText, type Counter } from '../facts';
import { drawGuideWords, makeGuide } from '../make/guide';
import { drawPortrait } from '../portrait';
import { traceLine } from '../../telemetry';
import { cueLine } from '../../sound/cue';
import { END_DONE, quietNow, stepAt, stepBox, stepOn, viaIntro, WALL, type Introducer } from '../../intro/intro';

const IDLE_LINE = 'No one is at the counter.';
const CART_LINE = "Josiah's cart is in.";

/** What the player is reading now: the talk, how far in, and the shop's line if the last command was refused. */
export interface Reading {
  talk: Talk;
  index: number;
  message: string | null;
}

export interface Hands {
  advance(): void;
  send: Send;
  /** Opens the visit's diagnosis; `control` is "Look into it", so a table that will not come can shake it. */
  openCase(control: HTMLElement): void;
  /** Opens the wait the settled counter offers (the state's `offered_wait`). */
  openWait(): void;
  /** Closes the slip: "Go on" at a done slot's last line. It passes no time; the bar's End does that. */
  closeSlip(): void;
  /** Marks an introduction's step done, then carries on (intro/intro.ts). */
  introduce: Introducer;
  /** Clears what the last command's reply left on the slip, so a step waiting for a quiet moment can show. */
  clearTalk(): void;
}

/** What an introduction's step can light on the counter: every target but the back room's own. */
const ON_COUNTER = [WALL, 'wait_offer', 'open_mortar', 'open_shelves', END_DONE, 'open_grimoire', 'open_calendar', 'open_window',
  'end_slot', 'to_back_room'];

export interface Parts {
  /** The picture the line being read names, over the room behind the talk; a hidden placeholder when it names none. */
  scene: HTMLElement;
  portrait: HTMLElement;
  slip: HTMLElement;
  work: HTMLElement;
  choices: HTMLElement;
}

export function drawParts(doc: Document, counter: Counter | null, reading: Reading, hands: Hands): Parts {
  const item = reading.talk.items[reading.index];
  traceLine(item?.line.id ?? null);
  if (item !== undefined) cueLine(doc, item.line, cueOf(item.line));
  const ready = counter !== null && atEnd(reading.talk, reading.index);
  const shown = counter?.visit ?? null;
  const guide = makeGuide(counter, ready);
  const quiet = ready && quietNow(counter, item);
  const intros = quiet ? counter?.introductions ?? null : counter === null ? null : { ...counter.introductions, step: null };
  const wait = shown === null ? counter?.offeredWait ?? null : null;
  const openWait = viaIntro(intros, 'wait_offer', () => hands.openWait(), hands.introduce) ?? (() => hands.openWait());
  const offered = wait === null || counter === null ? null
    : { ...offer('wait_offer', { event: wait.name, day: landsText(wait.preview.arrives, wait.preview.slot, counter.day.number) }, openWait), ...(stepAt(intros, 'wait_offer') === null ? {} : { lit: true as const }) };
  const goOn = ready && guide === null ? goOnSpec(shown) : null;
  const done = goOn === null && counter !== null && shown === null && counter.slotDone;
  // A reply still on the slip while a step waits: "Go on" clears it, and the quiet moment, with its step, comes after.
  const waiting = ready && !quiet && shown === null && !done && counter?.introductions.step != null;
  const finish = goOn !== null ? (control: HTMLElement) => hands.send(goOn.command.kind, goOn.command.payload, control)
    : done && item !== undefined ? () => hands.closeSlip() : waiting ? () => hands.clearTalk() : null;
  const step = quiet ? stepOn(intros, ON_COUNTER) : null;
  const choices = counter === null ? el(doc, 'div', 'choices')
    : guide !== null ? drawGuideWords(doc, guide.open, 'choices')
      : drawChoices(doc, counter.visit, ready, reading.message, hands.send, counter.slot.id, offered, hands.openCase);
  if (step !== null) choices.prepend(stepBox(doc, step, hands.introduce, step.points_at !== END_DONE));
  return {
    scene: drawScene(doc, counter, item?.line ?? null),
    portrait: drawPortrait(doc, item === undefined ? null : personOf(item), item === undefined ? null : cueOf(item.line)),
    // Once play is over the end card says it; an idle "No one is at the counter" under it would say play goes on. On a cart afternoon the idle line says the cart is in.
    slip: drawSlip(doc, reading.talk, reading.index, hands.advance, counter === null || counter.endCard != null ? null : counter.sourcing.some((s) => s.lot) ? CART_LINE : IDLE_LINE, finish),
    work: drawWork(doc, shown, ready, counter?.slot ?? null),
    choices,
  };
}

function drawScene(doc: Document, counter: Counter | null, line: LineView | null): HTMLElement {
  const pane = counter === null ? null : drawBackdrop(doc, counter, line, 'counter-view');
  const scene = pane ?? el(doc, 'div', 'scene-pane none');
  scene.dataset['key'] = pane === null ? '' : JSON.stringify([line?.backdrop, line?.figures, line?.light]);
  return scene;
}

/** Puts keyboard focus back on the control that carries the player on: the next-line button, else the guide's lit
 * control, else the first choice. */
export function refocus(room: HTMLElement | undefined): void {
  const go = room?.querySelector<HTMLElement>('.slip .go');
  if (go === null || go === undefined) { room?.querySelector<HTMLElement>('.obj.target, .choices .choice')?.focus(); return; }
  go.focus({ preventScroll: true });
  go.closest('.slip')?.scrollIntoView?.({ block: 'nearest' });
}

/** Swaps freshly drawn parts into a drawn room, each in the place of its predecessor. Focus follows if it was in the room. */
export function refresh(room: HTMLElement, parts: Parts): void {
  const focused = room.contains(room.ownerDocument.activeElement);
  const shown = room.querySelector<HTMLElement>('.scene-pane');
  if (shown?.dataset['key'] !== parts.scene.dataset['key']) {
    takeOver(parts.scene, shown);
    shown?.replaceWith(parts.scene);
    fitBackdrop(parts.scene);
  }
  room.querySelector('.portrait')?.replaceWith(parts.portrait);
  room.querySelector('.slip')?.replaceWith(parts.slip);
  room.querySelector('.case-slot')?.replaceWith(parts.work);
  room.querySelector('.choices')?.replaceWith(parts.choices);
  if (focused) refocus(room);
}
