// Making's guided First (docs/decisions/teaching.md, "Minigames teach by trying, not by text"): while a scene whose
// `guides_make` names a recipe is at the counter, its lines are read and the API lists that recipe as makeable, the
// counter allows one action at a time, each saying why: open the mortar, then make it. Keyed on the recipe id; the
// words are authored here, as the diagnosis guide's are.
import type { Counter } from '../facts';
import { el } from '../dom';

export interface Words {
  do: string;
  why: string;
}

export interface MakeGuide {
  recipe: string;
  open: Words;
  make: Words;
}

const GUIDES: Record<string, MakeGuide> = {
  sleep_tea: {
    recipe: 'sleep_tea',
    open: { do: 'Open the mortar.', why: 'Remedies are made at the mortar, from what the shop holds.' },
    make: { do: 'Make sleep tea for Bryony.', why: 'It takes the one valerian root the label asks for, and the hours on its card are spent when you make it. The tea is set aside for her, and she calls back to collect it.' },
  },
};

/** The guide now: only once the beat's lines are read, and only while its recipe can be made. */
export function makeGuide(counter: Counter | null, ready: boolean): MakeGuide | null {
  const recipe = counter?.visit?.guides_make ?? null;
  if (counter === null || !ready || recipe === null || !counter.recipes.some((r) => r.id === recipe && r.refused === null)) return null;
  return GUIDES[recipe] ?? null;
}

/** The step's words, where the choices would be: a status, so a screen reader hears it. */
export function drawGuideWords(doc: Document, words: Words, className: string): HTMLElement {
  const box = el(doc, 'div', `${className} make-guide`, el(doc, 'p', 'now', words.do), el(doc, 'p', 'reason', words.why));
  box.setAttribute('role', 'status');
  return box;
}
