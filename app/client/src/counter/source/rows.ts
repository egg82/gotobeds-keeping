// What the supplies sheet says of each way of bringing stock in the API lists: its name, when it comes, what it
// brings and takes, its hours, and the command. The numbers and refusals are the server's; the page only words them.
import type { HeldForView, SourcingView } from '../../api';
import { dayText, takesFigure } from '../facts';
import type { Figure } from '../figure';

export interface SourceRow {
  name: string;
  /** "With the carter today", "In Bryony's basket on Thursday 5 February" for what a forager brings later, or the herb
   * bed's week: whether it was picked this week, from the server's `tended_this_week`. */
  when: string | null;
  /** "Takes 2 h". */
  cost: Figure;
  /** False when `source` would be refused now: the card stays, its button shakes. */
  takeable: boolean;
  command: { kind: 'source'; payload: { sourcing: string } };
}

/** "the carter" from the calendar's display name "The carter": it sits mid-sentence. */
function midSentence(name: string): string {
  return name.startsWith('The ') ? `the ${name.slice(4)}` : name;
}

/** The herb bed's line while this week's growth waits, and once it was picked this week. */
export const BED_GROWS_TEXT = 'The bed grows once a week, on Monday.';
export const BED_PICKED_TEXT = 'You picked the bed this week. It grows again on Monday.';

function whenText(view: SourcingView): string | null {
  if (view.tended_this_week !== null) return view.tended_this_week ? BED_PICKED_TEXT : BED_GROWS_TEXT;
  if (view.arrives !== null) {
    const basket = view.brought_by === null ? 'In the basket' : `In ${view.brought_by.called}'s basket`;
    return `${basket} on ${dayText(view.arrives)}`;
  }
  return view.comes_with === null ? null : `With ${midSentence(view.comes_with)} today`;
}

export function sourceRowOf(view: SourcingView): SourceRow {
  return {
    name: view.name,
    when: whenText(view),
    cost: takesFigure(view.hours),
    takeable: view.takeable,
    command: { kind: 'source', payload: { sourcing: view.id } },
  };
}

/** The lines a card carries when its cap cuts what it brings, one per thing cut, in the card's order: how many of it the
 * shelf holds, and how many are not picked. Empty when nothing is cut. */
export function clippedText(view: SourcingView): string[] {
  if (view.cap === null) return [];
  return view.brings.filter((b) => b.clipped > 0).map((b) =>
    `The shelf holds ${view.cap} ${b.ingredient.name.toLowerCase()} at most, so ${b.clipped} ${b.clipped === 1 ? "isn't" : "aren't"} picked.`);
}

function lower(name: string): string {
  return name.charAt(0).toLowerCase() + name.slice(1);
}

/** Whose promise needs a thing a sourcing takes, from the API's `held_for` for it: "Wilf's forgetting needs it." under a
 * pay choice, "Wilf's forgetting needs the valerian." on a card that cannot take it, with `item` its name. A villager
 * owed the thing itself, made, reads "Nan Teale is waiting on it." / "Nan Teale is waiting on the linctus.". Null when no
 * promise holds it. */
export function heldForText(held: HeldForView[], item: string | null = null): string | null {
  if (held.length === 0) return null;
  const it = item === null ? 'it' : `the ${lower(item)}`;
  const waiting = held.filter((h) => h.work === 'waiting').map((h) => `${h.villager.name} is waiting on ${it}.`);
  const works = held.filter((h) => h.work !== 'waiting').map((h) => `${h.villager.called}'s ${h.remedy === null ? 'forgetting' : lower(h.remedy.name)}`);
  if (works.length === 0) return waiting.join(' ');
  const who = works.length === 1 ? works[0] : `${works.slice(0, -1).join(', ')} and ${works[works.length - 1]}`;
  return [`${who} ${works.length === 1 ? 'needs' : 'need'} ${it}.`, ...waiting].join(' ');
}

/** Under a brought thing the cap leaves out entirely. */
export const NOT_PICKED_TEXT = 'Not picked';

/** "Brings ×2": a count beside a brought thing's name, nothing for a single one. */
export function countText(count: number): string {
  return count === 1 ? '' : ` ×${count}`;
}

/** The counter object opens the sheet while anything comes now, takeable or not. */
export function hasSourcing(sourcing: SourcingView[]): boolean {
  return sourcing.length > 0;
}
