// The ledger on the wall: each open commission pinned as a note with the villager, what the shop owes them once their
// diagnosis is settled, and the day it is open through. A date, never a countdown. A note the API marks `handable` can be
// handed over in one tap, and one it marks `declinable` turned down: neither costs hours, so nothing asks first.
import type { LedgerView, TermView } from '../../api';
import { el } from '../dom';
import { dayText } from '../facts';
import type { Send } from './choices';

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
    owes: entry.owes !== null ? `${entry.owes.name} owed`
      : entry.works !== null ? (entry.nights > 1 ? `Keeping owed, ${entry.nights} nights left` : 'Keeping owed')
      : entry.forgets !== null ? 'Forgetting owed' : null,
    due: `By ${dayText(entry.due)}`,
    hand: entry.handable ? { kind: 'hand_over', payload: { visit: entry.visit } } : null,
    decline: entry.declinable ? { kind: 'decline', payload: { visit: entry.visit } } : null,
    asked: entry.taken === null ? null : askedText(entry.taken),
    terms: entry.terms.map((t) => ({ label: t.name, payload: { visit: entry.visit, term: t.term } })),
  };
}

function drawNote(doc: Document, note: Note, send: Send): HTMLElement {
  const li = el(doc, 'li', 'note', el(doc, 'b', 'who', note.who));
  li.dataset['visit'] = note.visit;
  if (note.owes !== null) li.append(el(doc, 'span', 'owes', note.owes));
  li.append(el(doc, 'span', 'due', note.due));
  if (note.asked !== null) li.append(el(doc, 'span', 'asked', note.asked));
  for (const term of note.terms) {
    const button = el(doc, 'button', 'obj hand', term.label);
    button.type = 'button';
    button.addEventListener('click', () => send('terms', term.payload, button));
    li.append(button);
  }
  for (const [label, act] of [['Hand over', note.hand], ['Turn it down', note.decline]] as const) {
    if (act === null) continue;
    const button = el(doc, 'button', 'obj hand', label);
    button.type = 'button';
    button.addEventListener('click', () => send(act.kind, act.payload, button));
    li.append(button);
  }
  return li;
}

export function drawLedger(doc: Document, entries: LedgerView[], send: Send): HTMLElement {
  const wall = el(doc, 'ul', 'ledger');
  wall.setAttribute('aria-label', 'Commissions');
  for (const entry of entries) wall.append(drawNote(doc, noteOf(entry), send));
  return wall;
}
