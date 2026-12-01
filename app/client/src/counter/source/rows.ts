// What the afternoon's sheet says of each way of bringing stock in the API lists: its name, when it comes, what it
// brings and takes, its hours, and the command. The numbers and refusals are the server's; the page only words them.
import type { SourcingView } from '../../api';
import { takesText } from '../facts';

export interface SourceRow {
  name: string;
  /** "With the carter today"; null for the herb bed, which is always there. */
  when: string | null;
  /** "Takes 2 hours". */
  cost: string;
  /** False when `source` would be refused now: the card stays, its button shakes. */
  takeable: boolean;
  command: { kind: 'source'; payload: { sourcing: string } };
}

/** "the carter" from the calendar's display name "The carter": it sits mid-sentence. */
function midSentence(name: string): string {
  return name.startsWith('The ') ? `the ${name.slice(4)}` : name;
}

export function sourceRowOf(view: SourcingView): SourceRow {
  return {
    name: view.name,
    when: view.comes_with === null ? null : `With ${midSentence(view.comes_with)} today`,
    cost: takesText(view.hours),
    takeable: view.takeable,
    command: { kind: 'source', payload: { sourcing: view.id } },
  };
}

/** "Brings ×2": a count beside a brought thing's name, nothing for a single one. */
export function countText(count: number): string {
  return count === 1 ? '' : ` ×${count}`;
}

/** The counter object opens the sheet while anything comes this afternoon, takeable or not. */
export function hasSourcing(sourcing: SourcingView[]): boolean {
  return sourcing.length > 0;
}
