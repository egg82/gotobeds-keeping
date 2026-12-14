// What the mortar sheet says of each recipe the API lists: what it makes, what it uses, its hours (and the hours left when
// the API says they refuse it), what the stock lacks and where it comes from, and the command that makes it. The page
// lists what it is given and works nothing out.
import type { RecipeView, StockView } from '../../api';
import { costFigures, type MakeRefusal, type SlotFacts } from '../facts';
import { needsLines, namesText, promiseNeedsLines } from '../needs';
import type { Figure } from '../figure';
import { heldForText } from '../source/rows';

export interface Use {
  name: string;
  icon: string | null;
  /** "Salt ×2"; a single one is just its name. */
  text: string;
}

export interface Row {
  makes: string;
  uses: Use[];
  /** "Takes 2 h", then "1 h left" when the hours refuse it. */
  cost: Figure[];
  /** Why the hours or the stock refuse the make now (the API's `refused`): the card's Make stands down. Null when it can be made. */
  refused: MakeRefusal | null;
  /** Whose promise each input the shop holds is kept for ("Lettice's forgetting needs the sage."), from the API's `held_for`: a
   * Make may still spend it, so the card says so before the player commits. Empty when none is. */
  held: string[];
  /** What the stock lacks, a line per first source (the API's `missing`): "Needs comfrey · Ebba's herb bed, afternoons". */
  needs: string[];
  /** The ingredients the stock lacks, for the stood-down Make's name ("angelica and comfrey"); empty when it lacks none. */
  short: string;
  hours: number;
  /** Whose hand the recipe is in: Ebba's slanted violet, or the shopkeeper's own upright ink. */
  author: 'ebba' | 'you';
  /** Its memory is spent: the card shows a blank label, and making it again relearns it at the hours shown. */
  forgotten: boolean;
  command: { kind: 'make'; payload: { recipe: string } };
  /** Who it may be made for: each owed commission wanting it (`aside`, their first name), the shelf being the other
   * answer; empty when nobody is owed it. `needs` is what the card says of what the stock lacks while that one is chosen:
   * their promise's own cart line in place of the generic source. */
  owedTo: { visit: string; who: string; needs: string[] }[];
  /** The commission chosen until the player changes it: the one owed, when only one is; null otherwise. */
  preselected: string | null;
}

/** What `make` sends for `row` made for `aside` (a commission's visit) or for the shelf (null). */
export function makePayload(row: Row, aside: string | null): Record<string, string> {
  return aside === null ? { ...row.command.payload } : { ...row.command.payload, aside };
}

/** `slot`: the slot now, for the hours left beside a make the hours refuse. */
export function rowOf(recipe: RecipeView, slot: SlotFacts | null = null): Row {
  return {
    makes: recipe.makes.name,
    uses: recipe.inputs.map((input) => ({
      name: input.ingredient.name,
      icon: input.ingredient.icon,
      text: input.count === 1 ? input.ingredient.name : `${input.ingredient.name} ×${input.count}`,
    })),
    cost: costFigures(recipe.hours, recipe.refused === 'not_in_stock' ? null : recipe.refused, slot),
    refused: recipe.refused,
    held: recipe.inputs.flatMap((i) => heldForText(recipe.held_for.filter((h) => h.item.id === i.ingredient.id), i.ingredient.name) ?? []),
    needs: needsLines(recipe.missing),
    short: namesText(recipe.missing, true),
    hours: recipe.hours,
    author: recipe.author,
    forgotten: recipe.forgotten,
    command: { kind: 'make', payload: { recipe: recipe.id } },
    owedTo: recipe.owed_to.map((o) => ({ visit: o.visit, who: o.villager.name.split(' ')[0] ?? o.villager.name,
      needs: promiseNeedsLines(recipe.missing, o) })),
    preselected: recipe.preselected,
  };
}

/** One line of the stock readout: the thing's name and icon, and how many the shop holds. */
export interface Held {
  id: string;
  name: string;
  icon: string | null;
  count: string;
  noMore: boolean;
  ebbaNotes: string[];
}

export function heldOf(item: StockView): Held {
  return { id: item.id, name: item.name, icon: item.icon, count: `×${item.count}`, noMore: item.no_more, ebbaNotes: item.ebba_notes };
}

/** One tray on the counter top: everything the shop holds of one kind (the stock's `kind` field). */
export interface Tray {
  kind: string;
  label: string;
  held: Held[];
}

const TRAY_LABELS: Record<string, string> = { ingredient: 'Ingredients', remedy: 'Remedies' };

/** The stock as trays, one per kind in the order the kinds first appear, each item in the API's order. */
export function traysOf(stock: StockView[]): Tray[] {
  const trays: Tray[] = [];
  for (const item of stock) {
    let tray = trays.find((t) => t.kind === item.kind);
    if (tray === undefined) {
      tray = { kind: item.kind, label: TRAY_LABELS[item.kind] ?? item.kind.charAt(0).toUpperCase() + item.kind.slice(1), held: [] };
      trays.push(tray);
    }
    tray.held.push(heldOf(item));
  }
  return trays;
}
