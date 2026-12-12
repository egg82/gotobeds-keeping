// What the supplies sheet says of each way of bringing stock in the API lists: its name, when it comes, what it
// brings and takes, its hours, and the command. The numbers and refusals are the server's; the page only words them.
import type { SourcingView } from '../../api';
import { dayText, takesFigure } from '../facts';
import type { Figure } from '../figure';

export interface SourceRow {
  name: string;
  /** "With the carter today", or "In Bryony's basket on Thursday 5 February" for what a forager brings later; null for
   * the herb bed, which is always there. */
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

/** "Bryony" from "Bryony Teale": the shop knows its forager by her first name. */
export function firstName(name: string): string {
  return name.split(' ')[0] ?? name;
}

function whenText(view: SourcingView): string | null {
  if (view.arrives !== null) {
    const basket = view.brought_by === null ? 'In the basket' : `In ${firstName(view.brought_by)}'s basket`;
    return `${basket} on ${dayText(view.arrives)}`;
  }
  if (view.route) return "In Bryony's basket today";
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

/** "Brings ×2": a count beside a brought thing's name, nothing for a single one. */
export function countText(count: number): string {
  return count === 1 ? '' : ` ×${count}`;
}

/** The order the sheet lists them in: Bryony's routes first on a picking afternoon, then the rest as the API gave them. */
export function sheetOrder(sourcing: SourcingView[]): SourcingView[] {
  return [...sourcing.filter((view) => view.route), ...sourcing.filter((view) => !view.route)];
}

/** The counter object opens the sheet while anything comes now, takeable or not. */
export function hasSourcing(sourcing: SourcingView[]): boolean {
  return sourcing.length > 0;
}
