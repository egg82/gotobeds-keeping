// What a trade does to the shop's stock and what an offered thing is for, drawn from the API's `holdings`: the numbers,
// the known remedies, Ebba's labels and the owed commissions are the server's, the page only words them.
import type { HoldingView } from '../../api';

/** "Holds 0 now, 1 after", or "Holds 2, unchanged" when the trade leaves it as it is. */
export function holdsText(h: HoldingView): string {
  return h.held_now === h.held_after ? `Holds ${h.held_now}, unchanged` : `Holds ${h.held_now} now, ${h.held_after} after`;
}

/** What an ingredient is used in among the remedies the shopkeeper knows; says so plainly when none is known yet. A
 * counter remedy has no use line: no recipe takes one. */
export function usedText(h: HoldingView): string | null {
  if (h.kind === 'remedy') return null;
  return h.used_in.length === 0 ? 'Not used in anything you know yet' : `Used in: ${h.used_in.map((r) => r.name).join(', ')}`;
}

/** Ebba's label for a counter remedy, when she left one. */
export function labelText(h: HoldingView): string | null {
  return h.label === null ? null : `Ebba's label: ${h.label}`;
}

/** One warning for each owed commission the trade would leave short, e.g. "Bryony's Sleep tea is owed: 0 left after". */
export function owedTexts(h: HoldingView): string[] {
  return h.owed.map((o) => `${o.villager.name}'s ${h.name} is owed: ${o.left_after} left after`);
}
