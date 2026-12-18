// The ledger on the wall: each open commission pinned as a note with the villager, what the shop owes them once their
// diagnosis is settled, what its make lacks and where that comes from while none is on the shelf (the mortar card's line),
// and the day it is open through. A date, never a countdown. A note the API marks `asidable` can
// have a remedy from the shelf set aside for it in one tap, and one it marks `declinable` turned down: neither costs
// hours, so nothing asks first. Once one is set aside the note says whom it was made for and when they call back for it:
// there is nothing to hand over, since their return takes it. Below them, each want the shop has: its own line, then the
// arrival it waits on or, once that has come, the API's line on when it can be made, and, while the mortar offers its
// make, what it takes (with the hours left when the API says they refuse it); it can be turned down the same way.
import type { LedgerView, RecipeView, TermView, WantView } from '../../api';
import type { LetGoAsk } from '../time/let-it-go';
import { el } from '../dom';
import { costFigures, dayFactsOf, dayText, slotPhrase, type SlotFacts } from '../facts';
import { cartText, lineText, namesText, needsLines } from '../needs';
import { priceEl } from '../figure';
import { bookAwayNote } from '../room/assessor';
import { termsCard, type Send } from './choices';
import { actionButton, decision, region } from '../../actions/vocabulary';

/** Opens the confirm for letting a commission go, over the control that asked. */
export type OpenLetGo = (ask: LetGoAsk, control: HTMLElement) => void;

/** What one note says and offers: `owes` names what a settled diagnosis is owed (a remedy, or night work), "Not
 * answered yet" before, or whom the remedy set aside was made for (`owesText`); `due` the day it is open through, or, once a remedy is
 * set aside, when they call back for it; `aside` is null unless one can be set aside from the shelf now. */
export interface Note {
  visit: string;
  who: string;
  owes: string | null;
  /** What the owed remedy's make lacks, a line per first source, or, lacking nothing, what it uses ("Uses valerian"), from
   * the API's `needs`; empty when it sends none (a remedy on the shelf, set aside, or not owed). */
  needs: string[];
  due: string;
  aside: { kind: 'set_aside'; payload: { visit: string } } | null;
  /** Taking the unit set aside for another villager's promise for the same remedy, from the API's `move`, while this
   * promise lacks one and none is on the shelf to set aside; null otherwise. */
  move: { kind: 'move_aside'; payload: { visit: string; source: string }; remedy: string; who: string } | null;
  /** The API's dated line for the next cart that brings what the make lacks, and the last one it missed; null when it sends none. */
  cartNext: string | null;
  cartMissed: string | null;
  /** Turning it down, while it is not yet promised; null otherwise. */
  decline: { kind: 'decline'; payload: { visit: string } } | null;
  /** Letting it go now, once work is promised on it: what the confirm says; null otherwise. */
  letGo: LetGoAsk | null;
  /** The term asked for the work, paid when it is done; null when none was. */
  asked: string | null;
  /** The terms still to ask, while they are being asked (work promised from the wall, until the slot ends). */
  terms: { label: string; payload: { visit: string; term: string } }[];
  /** Why its remedy can't be promised now, when the API says no counter time is left before it falls due; null otherwise. */
  short: string | null;
}

/** What the patron owes for the work once it is done, from the term's fields: the rarity's items, the secret's page, or
 * nothing asked. */
export function askedText(term: TermView): string {
  if (term.kind === 'rarity') return `Owes you ${term.brings.map((h) => `${h.held_after - h.held_now} ${h.name}`).join(', ')}`;
  if (term.kind === 'secret') return `Owes you a page in the grimoire: ${term.page ?? ''}`;
  return 'Asked nothing';
}

/** When a villager calls back, from the slot the API gives and today's day number: "this afternoon", "tomorrow
 * morning", or "on Tuesday morning". */
export function callBackWhen(back: NonNullable<LedgerView['calls_back']>, today: number): string {
  if (back.day.day === today) return slotPhrase(back.slot);
  if (back.day.day === today + 1) return `tomorrow ${back.slot}`;
  return `on ${dayFactsOf(back.day).weekday} ${back.slot}`;
}

/** The note's title: what is owed, "Not answered yet" for a commission not yet diagnosed (the API's five owed fields
 * all null), or for a calling back what the patron left with the shop ("The mare's browband to call back"). */
function owesText(entry: LedgerView, first: string): string | null {
  if (entry.owes !== null) return entry.set_aside ? `${entry.owes.name}, made for ${first}` : `${entry.owes.name} owed`;
  if (entry.works !== null) return entry.ring === null ? 'Keeping owed' : `${entry.ring} owed`;
  if (entry.releases !== null) return entry.ring === null ? 'Release owed' : `${entry.ring} to release`;
  if (entry.forgets !== null) return 'Forgetting owed';
  if (entry.calls === null) return 'Not answered yet';
  const left = entry.left_with_you ?? entry.ring;
  return left === null ? null : `${left.charAt(0).toUpperCase()}${left.slice(1)} to call back`;
}

/** What an owed note says of the remedy's make: what it lacks and where that comes from, or what it uses when the stock
 * covers it. The ingredient of the dated cart line (`cart_next`) is left out: that line says where it comes from. While
 * the API's `squeeze` stands, the line for its ingredient ends with its line ("· Wilf needs it too"), on a line of its own.
 * An ingredient in `no_cart` gets the API's line in place of its needs line ("No cart brings camphor before this falls due."). */
function noteNeeds(entry: LedgerView): string[] {
  const { needs, cart_next: dated, squeeze, no_cart: none } = entry;
  const too = squeeze === null ? '' : ` · ${lineText(squeeze.line)}`;
  if (!needs.some((n) => n.short > 0)) return needs.length === 0 ? [] : [`Uses ${namesText(needs)}${too}`];
  const rest = needs.filter((n) => n.ingredient.id !== dated?.ingredient.id && !none.some((c) => c.ingredient.id === n.ingredient.id));
  const own = rest.filter((n) => n.short > 0 && n.ingredient.id === squeeze?.ingredient.id);
  return [...needsLines(rest.filter((n) => !own.includes(n))), ...needsLines(own).map((line) => `${line}${too}`), ...none.map((c) => lineText(c.line))];
}

/** The dated cart line, then the squeeze's line when the squeeze is on its ingredient, then the clause saying no other cart
 * brings it when it is the only cart left in the window. */
function cartNextText(entry: LedgerView): string | null {
  if (entry.cart_next === null) return null;
  const too = entry.squeeze !== null && entry.squeeze.ingredient.id === entry.cart_next.ingredient.id ? ` · ${lineText(entry.squeeze.line)}` : '';
  return cartText(entry.cart_next, too);
}

/** What a note says when the API's `no_counter_time` is set, as the counter says a night too short; with `book_away` set
 * it says when the book comes back instead. */
export const NO_COUNTER_TIME = 'No counter time is left before this falls due.';

/** What a note says when the API's `not_known_in_time` is set: the recipe won't be known before the due day. */
export const NOT_KNOWN_IN_TIME = "You won't know how to make this before it's due, so you can't promise it.";

/** `today`: the day number the note is read on, for when a villager calls back; `forgotEbba`: the book is no longer hers. */
export function noteOf(entry: LedgerView, today = 0, forgotEbba = false): Note {
  const first = entry.villager.called;
  return {
    visit: entry.visit,
    who: entry.villager.name,
    owes: owesText(entry, first),
    needs: noteNeeds(entry),
    due: entry.calls_back !== null ? `${first} calls back for it ${callBackWhen(entry.calls_back, today)}.` : `By ${dayText(entry.due)}`,
    aside: entry.asidable ? { kind: 'set_aside', payload: { visit: entry.visit } } : null,
    move: entry.move !== null && !entry.asidable
      ? { kind: 'move_aside', payload: { visit: entry.visit, source: entry.move.source }, remedy: entry.move.remedy.name, who: entry.move.villager.called }
      : null,
    cartNext: cartNextText(entry),
    cartMissed: entry.cart_missed === null ? null : lineText(entry.cart_missed.line),
    decline: entry.declinable ? { kind: 'decline', payload: { visit: entry.visit } } : null,
    letGo: entry.let_go === null ? null : { visit: entry.visit, first, view: entry.let_go },
    asked: entry.taken === null ? null : askedText(entry.taken),
    terms: entry.terms.map((t) => ({ label: t.name, payload: { visit: entry.visit, term: t.term } })),
    short: entry.book_away !== null ? bookAwayNote(entry.book_away, forgotEbba)
      : entry.not_known_in_time ? NOT_KNOWN_IN_TIME : entry.no_counter_time ? NO_COUNTER_TIME : null,
  };
}

function drawNote(doc: Document, note: Note, offered: TermView[], send: Send, letGo: OpenLetGo): HTMLElement {
  const li = decision(el(doc, 'li', 'note', el(doc, 'b', 'who', note.who)));
  li.dataset['visit'] = note.visit;
  if (note.owes !== null) li.append(el(doc, 'span', 'owes', note.owes));
  li.append(...note.needs.map((line) => el(doc, 'span', 'needs', line)));
  if (note.cartNext !== null) li.append(el(doc, 'span', 'needs', note.cartNext));
  li.append(el(doc, 'span', 'due', note.due));
  if (note.cartMissed !== null) li.append(el(doc, 'span', 'needs', note.cartMissed));
  if (note.short !== null) li.append(el(doc, 'span', 'needs', note.short));
  if (note.asked !== null) li.append(el(doc, 'span', 'asked', note.asked));
  const visit = note.visit;
  if (note.terms.length > 0) {
    const asks = note.terms.map((term) => actionButton(doc, 'note_term', { name: term.label, visit }, 'obj', (b) => send('terms', term.payload, b)));
    li.append(el(doc, 'div', 'terms-ask', el(doc, 'div', 'terms-asks', ...asks), termsCard(doc, offered)));
  }
  if (note.aside !== null) {
    const aside = note.aside;
    li.append(actionButton(doc, 'set_aside', { visit }, 'obj hand', (b) => send(aside.kind, aside.payload, b)));
  }
  if (note.move !== null) {
    const move = note.move;
    li.append(actionButton(doc, 'move_aside', { visit, remedy: move.remedy, who: move.who }, 'obj hand move', (b) => send(move.kind, move.payload, b)));
  }
  if (note.decline !== null) {
    const decline = note.decline;
    li.append(actionButton(doc, 'note_turn_down', { visit }, 'obj hand quiet', (b) => send(decline.kind, decline.payload, b)));
  }
  if (note.letGo !== null) {
    const ask = note.letGo;
    li.append(actionButton(doc, 'let_it_go', { visit, who: ask.first }, 'obj hand quiet under', (b) => letGo(ask, b)));
  }
  return li;
}

/** What a want's note says under its line, a whole sentence like the line above it: while its goods are still to come,
 * the arrival and the day it comes ("The carter comes on Tuesday.", or "today" on `today`, the day's number); once they
 * have come, the API's `under` line when it has one, else nothing. A want that waits on no event names no arrival. */
export function wantUnder(want: WantView, today: number): string | null {
  if (want.come) return want.under === null ? null : want.under.spans.map((s) => s.text).join('');
  if (want.event_name === null) return null;
  if (want.arrives === null) return `${want.event_name} has no day set.`;
  return `${want.event_name} comes ${want.arrives.day === today ? 'today' : `on ${dayFactsOf(want.arrives).weekday}`}.`;
}

/** A want: the shop's own line, what `wantUnder` says, what its make takes while the mortar offers it (`offered`, the
 * recipe ids the API lists with nothing missing: those it accepts and those only the hours refuse) with the hours left
 * when they refuse it,
 * and turning it down. It is never owed, so it has no due day. */
function drawWant(doc: Document, want: WantView, send: Send, today: number, slot: SlotFacts | null, offered: string[]): HTMLElement {
  const li = decision(el(doc, 'li', 'note want', el(doc, 'b', 'who', want.line.spans.map((s) => s.text).join(''))));
  li.dataset['visit'] = want.scene;
  const under = wantUnder(want, today);
  if (under !== null) li.append(el(doc, 'span', 'due', under));
  if (offered.includes(want.recipe)) li.append(priceEl(doc, costFigures(want.make_hours, want.make_refused, slot), 'cost'));
  const turnDown = (b: HTMLElement) => send('decline', { visit: want.scene }, b);
  li.append(want.who === null ? actionButton(doc, 'note_decline', { name: want.decline ?? '', visit: want.scene }, 'obj hand quiet', turnDown)
    : actionButton(doc, 'let_want_go', { who: want.who, visit: want.scene }, 'obj hand quiet', turnDown));
  return li;
}

/** The recipes a want's note may price: those the mortar lists with nothing missing (made now, or refused for the hours
 * alone). A make the stock refuses is the mortar's to explain, not the want's. */
export function offeredMakes(recipes: RecipeView[]): string[] {
  return recipes.filter((r) => r.missing.length === 0).map((r) => r.id);
}

/** `today`: the day number the wall is read on; `slot`, the slot now, for the hours left beside a want's make; `offered`,
 * the recipes the mortar lists now; `letGo` asks before a commission is let go; `forgotEbba`: the book is no longer hers. */
export function drawLedger(doc: Document, entries: LedgerView[], send: Send, wants: WantView[] = [], today = 0,
  slot: SlotFacts | null = null, offered: string[] = [], letGo: OpenLetGo = () => {}, forgotEbba = false): HTMLElement {
  const wall = region(el(doc, 'ul', 'ledger'), 'wall');
  wall.setAttribute('aria-label', 'Commissions');
  for (const entry of entries) wall.append(drawNote(doc, noteOf(entry, today, forgotEbba), entry.terms, send, letGo));
  for (const want of wants) wall.append(drawWant(doc, want, send, today, slot, offered));
  return wall;
}
