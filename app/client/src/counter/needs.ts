// Where an ingredient comes from, as the API's `NeedView` and `SourceView` fields say it: the one wording a stood-down make,
// an owed note and a diagnosis visit's card share. The page builds the words from the fields and works nothing out.
import type { NeedView, SourceView } from '../api';
import { capitalise } from './facts';

/** "Ebba's herb bed, afternoons", "The carter, Tuesday and Friday afternoons", "Traded by Wat", "Foraged by
 * Bryony when asked": one source, by its `kind`. */
export function sourceText(source: SourceView): string {
  if (source.kind === 'herb_bed') return "Ebba's herb bed, afternoons";
  const first = source.who?.name.split(' ')[0] ?? source.name ?? '';
  if (source.kind === 'trade') return `Traded by ${first}`;
  if (source.kind === 'forage') return `Foraged by ${first} when asked`;
  const days = source.weekdays.map(capitalise);
  return days.length === 0 ? first : `${first}, ${listed(days)} afternoons`;
}

/** "comfrey", "angelica and comfrey", "salt ×2": the ingredients, lower-cased as they sit inside a line, with a count past one. */
export function namesText(needs: NeedView[]): string {
  return listed(needs.map((n) => (n.count === 1 ? n.ingredient.name.toLowerCase() : `${n.ingredient.name.toLowerCase()} ×${n.count}`)));
}

/** One line per first source, in the order the needs come: "Needs comfrey · Ebba's herb bed, afternoons". Needs that share a
 * first source share a line ("Needs angelica and comfrey · …"); a need nothing brings in gets a line of its own with no
 * source. Each line names only the first of an ingredient's sources, the one its content lists first. */
export function needsLines(needs: NeedView[]): string[] {
  const groups = new Map<string, NeedView[]>();
  for (const need of needs) {
    const source = need.sources[0];
    const key = source === undefined ? '' : sourceText(source);
    groups.set(key, [...(groups.get(key) ?? []), need]);
  }
  return [...groups].map(([where, group]) => (where === '' ? `Needs ${namesText(group)}` : `Needs ${namesText(group)} · ${where}`));
}

function listed(words: string[]): string {
  return words.length <= 1 ? (words[0] ?? '') : `${words.slice(0, -1).join(', ')} and ${words[words.length - 1] ?? ''}`;
}
