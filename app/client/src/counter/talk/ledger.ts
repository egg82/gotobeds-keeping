// The ledger on the wall: each open commission pinned as a note with the villager, what the shop owes them once their
// diagnosis is settled, and the day it is open through. A date, never a countdown. A note the API marks `handable` can be
// handed over in one tap, and one it marks `declinable` turned down: neither costs hours, so nothing asks first. Below
// them, each want the shop has: its own line, then the arrival it waits on or, once that has come, whether it can be made
// now, as the API says; it can be turned down the same way.
import type { LedgerView, TermView, WantView } from '../../api';
import { el } from '../dom';
import { dayFactsOf, dayText } from '../facts';
import type { Send } from './choices';
import { actionButton, decision, region } from '../../actions/vocabulary';

/** What one note says and offers: `owes` names what a settled diagnosis is owed (a remedy, or a keeping threaded at
 * night), null before; `hand` is null unless it can be handed over now. */
export interface Note {
  visit: string;
  who: string;
  owes: string | null;
  due: string;
  hand: { kind: 'hand_over'; payload: { visit: string } } | null;
  /** Turning it down, while it is not yet promised; null otherwise. */
  decline: { kind: 'decline'; payload: { visit: string } } | null;
  /** The term asked for the work, paid when it is done; null when none was. */
  asked: string | null;
  /** The terms still to ask, while they are being asked (work promised from the wall, until the slot ends). */
  terms: { label: string; payload: { visit: string; term: string } }[];
}

/** What the patron owes for the work once it is done, from the term's fields: the rarity's items, the secret's page, or
 * nothing asked. */
export function askedText(term: TermView): string {
  if (term.kind === 'rarity') return `Owes you ${term.brings.map((h) => `${h.held_after - h.held_now} ${h.name}`).join(', ')}`;
  if (term.kind === 'secret') return `Owes you a page in the grimoire: ${term.page ?? ''}`;
  return 'Asked nothing';
}

export function noteOf(entry: LedgerView): Note {
  return {
    visit: entry.visit,
    who: entry.villager.name,
    owes: entry.owes !== null ? `${entry.owes.name} owed` : entry.works !== null ? 'Keeping owed'
      : entry.forgets !== null ? 'Forgetting owed' : null,
    due: `By ${dayText(entry.due)}`,
    hand: entry.handable ? { kind: 'hand_over', payload: { visit: entry.visit } } : null,
    decline: entry.declinable ? { kind: 'decline', payload: { visit: entry.visit } } : null,
    asked: entry.taken === null ? null : askedText(entry.taken),
    terms: entry.terms.map((t) => ({ label: t.name, payload: { visit: entry.visit, term: t.term } })),
  };
}

/** `owedHere`: the note whose villager is at the counter now, owed what it holds; the choices row hands it over, so the
 * note does not. */
function drawNote(doc: Document, note: Note, send: Send, owedHere: boolean): HTMLElement {
  const li = decision(el(doc, 'li', 'note', el(doc, 'b', 'who', note.who)));
  li.dataset['visit'] = note.visit;
  if (note.owes !== null) li.append(el(doc, 'span', 'owes', note.owes));
  li.append(el(doc, 'span', 'due', note.due));
  if (note.asked !== null) li.append(el(doc, 'span', 'asked', note.asked));
  const visit = note.visit;
  for (const term of note.terms) li.append(actionButton(doc, 'note_term', { name: term.label, visit }, 'obj hand', (b) => send('terms', term.payload, b)));
  if (note.hand !== null && !owedHere) {
    const hand = note.hand;
    li.append(actionButton(doc, 'note_hand_over', { visit }, 'obj hand', (b) => send(hand.kind, hand.payload, b)));
  }
  if (note.decline !== null) {
    const decline = note.decline;
    li.append(actionButton(doc, 'note_turn_down', { visit }, 'obj hand quiet', (b) => send(decline.kind, decline.payload, b)));
  }
  return li;
}

/** What a want's note says under its line, a whole sentence like the line above it: while its goods are still to come,
 * the arrival and the day it comes ("The carter comes on Tuesday.", or "today" on `today`, the day's number); once they
 * have come, the API's `now` line while it can be made, else nothing. */
export function wantUnder(want: WantView, today: number): string | null {
  if (want.come) return want.now === null ? null : want.now.spans.map((s) => s.text).join('');
  if (want.arrives === null) return `${want.event_name} has no day set.`;
  return `${want.event_name} comes ${want.arrives.day === today ? 'today' : `on ${dayFactsOf(want.arrives).weekday}`}.`;
}

/** A want: the shop's own line, what `wantUnder` says, and turning it down. It is never owed, so it has no due day. */
function drawWant(doc: Document, want: WantView, send: Send, today: number): HTMLElement {
  const li = decision(el(doc, 'li', 'note want', el(doc, 'b', 'who', want.line.spans.map((s) => s.text).join(''))));
  li.dataset['visit'] = want.scene;
  const under = wantUnder(want, today);
  if (under !== null) li.append(el(doc, 'span', 'due', under));
  li.append(actionButton(doc, 'note_turn_down', { visit: want.scene }, 'obj hand quiet', (b) => send('decline', { visit: want.scene }, b)));
  return li;
}

/** `owedAtCounter`: the commission whose villager is at the counter, owed it (the counter's `owing.visit`), or null. */
export function drawLedger(doc: Document, entries: LedgerView[], send: Send, owedAtCounter: string | null = null,
  wants: WantView[] = [], today = 0): HTMLElement {
  const wall = region(el(doc, 'ul', 'ledger'), 'wall');
  wall.setAttribute('aria-label', 'Commissions');
  for (const entry of entries) wall.append(drawNote(doc, noteOf(entry), send, entry.visit === owedAtCounter));
  for (const want of wants) wall.append(drawWant(doc, want, send, today));
  return wall;
}
