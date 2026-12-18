// Where an ingredient comes from, as the API's `NeedView` and `SourceView` fields say it: the one wording a stood-down make,
// an owed note and a diagnosis visit's card share. The page builds the words from the fields and works nothing out.
import type { LedgerView, LineView, NeedView, SourceView } from '../api';
import { capitalise } from './facts';

/** "Ebba's herb bed, afternoons" ("Ebba's herb bed, from Monday" once the bed is picked this week, by the source's
 * `tended_this_week`), "The carter, Tuesday and Friday afternoons", "Traded by Wat", "Foraged by
 * Bryony when asked": one source, by its `kind`. */
export function sourceText(source: SourceView): string {
  if (source.kind === 'herb_bed') return source.tended_this_week ? "Ebba's herb bed, from Monday" : "Ebba's herb bed, afternoons";
  const first = source.who?.called ?? source.name ?? '';
  if (source.kind === 'trade') return `Traded by ${first}`;
  if (source.kind === 'forage') return `Foraged by ${first} when asked`;
  const days = source.weekdays.map(capitalise);
  return days.length === 0 ? first : `${first}, ${listed(days)} afternoons`;
}

/** "comfrey", "angelica and comfrey", "salt ×2": the ingredients, lower-cased as they sit inside a line, with a count past
 * one: what the recipe takes (`count`), or with `lacking` what the stock lacks (`short`). */
export function namesText(needs: NeedView[], lacking = false): string {
  return listed(needs.map((n) => {
    const count = lacking ? n.short : n.count;
    return count === 1 ? n.ingredient.name.toLowerCase() : `${n.ingredient.name.toLowerCase()} ×${count}`;
  }));
}

/** What a remedy made from `needs` takes, keyed on the stock (`short`): "uses valerian", "needs comfrey", or both, "uses
 * valerian, needs comfrey". Lower-case, to follow "Must be made · ". */
export function usesNeedsText(needs: NeedView[]): string {
  const held = needs.filter((n) => n.short === 0);
  const lacking = needs.filter((n) => n.short > 0);
  return [...(held.length > 0 ? [`uses ${namesText(held)}`] : []), ...(lacking.length > 0 ? [`needs ${namesText(lacking, true)}`] : [])].join(', ');
}

/** "Uses bog myrtle ×2": what a working's bundle binds that the shop holds (`short` 0), capitalised to stand as a price
 * part; null when it holds none of them, so what it lacks is said only by `needsLines`. */
export function usesPart(needs: NeedView[]): string | null {
  const held = needs.filter((n) => n.short === 0);
  return held.length === 0 ? null : `Uses ${namesText(held)}`;
}

/** One line per first source for what the stock lacks (`short` above 0), in the order the needs come: "Needs comfrey · Ebba's
 * herb bed, afternoons". Needs that share a first source share a line ("Needs angelica and comfrey · …"); a need nothing
 * brings in gets a line of its own with no source. Each line names only the first of an ingredient's sources, the one its
 * content lists first. Nothing lacking, no line. */
export function needsLines(needs: NeedView[]): string[] {
  const groups = new Map<string, NeedView[]>();
  for (const need of needs.filter((n) => n.short > 0)) {
    const source = need.sources[0];
    const key = source === undefined ? '' : sourceText(source);
    groups.set(key, [...(groups.get(key) ?? []), need]);
  }
  return [...groups].map(([where, group]) => (where === '' ? `Needs ${namesText(group, true)}` : `Needs ${namesText(group, true)} · ${where}`));
}

/** A line's spans as one string. */
export function lineText(line: LineView): string {
  return line.spans.map((s) => s.text).join('');
}

/** The API's cart answers for one promise (`LedgerView.cart_next`, `.no_cart`): the next cart in its window that brings what
 * the make lacks, or that none does. */
export interface CartAnswer {
  cart_next: LedgerView['cart_next'];
  no_cart: LedgerView['no_cart'];
}

/** The dated cart line, then the clause saying no other cart brings it when it is the only cart left in the window; `between` is
 * whatever the note puts between them ("Wilf needs it too"), already led by " · ". */
export function cartText(cart: NonNullable<LedgerView['cart_next']>, between = ''): string {
  return `${lineText(cart.line)}${between}${cart.last === null ? '' : ` · ${lineText(cart.last)}`}`;
}

/** What the make lacks said for one promise, the lines for the mortar card when its recipient is that promise: the API's
 * cart line, or "No cart brings it", in place of the generic source for an input a cart answers for, so a need under a
 * promise never says "The carter, Tuesdays and Fridays". Any other need keeps its first source. */
export function promiseNeedsLines(missing: NeedView[], cart: CartAnswer): string[] {
  const answered = (n: NeedView): boolean => n.ingredient.id === cart.cart_next?.ingredient.id || cart.no_cart.some((c) => c.ingredient.id === n.ingredient.id);
  return [...needsLines(missing.filter((n) => !answered(n))), ...(cart.cart_next === null ? [] : [cartText(cart.cart_next)]),
    ...cart.no_cart.map((c) => lineText(c.line))];
}

export function listed(words: string[]): string {
  return words.length <= 1 ? (words[0] ?? '') : `${words.slice(0, -1).join(', ')} and ${words[words.length - 1] ?? ''}`;
}
