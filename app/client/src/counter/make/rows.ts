// What the mortar sheet says of each recipe the API lists as makeable now: what it makes, what it uses, its hours, and
// the command that makes it. The page lists what it is given and works nothing out.
import type { RecipeView, StockView } from '../../api';
import { takesText } from '../facts';

export interface Use {
  name: string;
  icon: string | null;
  /** "Salt ×2"; a single one is just its name. */
  text: string;
}

export interface Row {
  makes: string;
  uses: Use[];
  cost: string;
  command: { kind: 'make'; payload: { recipe: string } };
}

export function rowOf(recipe: RecipeView): Row {
  return {
    makes: recipe.makes.name,
    uses: recipe.inputs.map((input) => ({
      name: input.ingredient.name,
      icon: input.ingredient.icon,
      text: input.count === 1 ? input.ingredient.name : `${input.ingredient.name} ×${input.count}`,
    })),
    cost: takesText(recipe.hours),
    command: { kind: 'make', payload: { recipe: recipe.id } },
  };
}

/** One line of the stock readout: the thing's name and icon, and how many the shop holds. */
export interface Held {
  id: string;
  name: string;
  icon: string | null;
  count: string;
}

export function heldOf(item: StockView): Held {
  return { id: item.id, name: item.name, icon: item.icon, count: `×${item.count}` };
}
