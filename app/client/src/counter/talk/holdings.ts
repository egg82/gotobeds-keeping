// What a trade does to the shop's stock and what an offered thing is for, drawn from the API's `holdings`: the numbers,
// the known remedies, Ebba's labels and the owed commissions are the server's, the page only words them.
import type { HoldingView } from '../../api';
import { change, figure, type Figure } from '../figure';

/** The stock the trade leaves: "0 → 1", or "2" when it leaves it as it is. */
export function holdsFigure(h: HoldingView): Figure {
  const same = h.held_now === h.held_after;
  return figure(change(h.held_now, h.held_after), same ? `Stock: ${h.held_now}, unchanged` : `Stock: ${h.held_now}, then ${h.held_after}`, 'Stock');
}

/** What an ingredient is used in among the recipes the shopkeeper knows; says so plainly when none is known yet, as a
 * recipe, so a counter remedy given that shares its name is not read as a use. A counter remedy has no use line: no
 * recipe takes one. */
export function usedText(h: HoldingView): string | null {
  if (h.kind === 'remedy') return null;
  return h.used_in.length === 0 ? 'Not in any recipe you know yet' : `Used in: ${h.used_in.map((r) => r.name).join(', ')}`;
}

/** Ebba's label for a counter remedy, when she left one. */
export function labelText(h: HoldingView): string | null {
  return h.label === null ? null : `Ebba's label: ${h.label}`;
}

/** The line under a remedy nothing makes or brings in again, drawn when the server says `no_more`. */
export const NO_MORE_TEXT = "You can't make more of this. Once it's gone, it's gone.";

/** One of Ebba's book lines about a remedy that cannot be made again, quoted as hers. */
export function ebbaNoteText(line: string): string {
  return `Ebba's note: \u201c${line}\u201d`;
}

/** One mark for each owed commission the trade would leave short: the villager's name and the stock it falls to ("1 → 0"). */
export function owedFigures(h: HoldingView): { who: string; figure: Figure }[] {
  return h.owed.map((o) => ({ who: o.villager.name,
    figure: figure(change(h.held_now, o.left_after), `${o.villager.name} is owed ${h.name}. Stock: ${h.held_now}, then ${o.left_after}`, 'Owed') }));
}
