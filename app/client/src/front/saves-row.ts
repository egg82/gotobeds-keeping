// One save on the notice board: a paper pinned up with its number, in-game date, village and feast, and Open and
// Remove. Remove asks once more on the same paper.
import type { SaveInfo } from '../api';
import { el } from '../counter/dom';
import { slipOf } from './model';
import { pb } from './sheet';
import { SAVES, number, removeAsk } from './text';

export interface RowHands {
  open(save: SaveInfo): void;
  ask(save: SaveInfo): void;
  keep(): void;
  remove(save: SaveInfo): void;
}

function facts(doc: Document, save: SaveInfo): HTMLElement[] {
  const s = slipOf(save);
  const said = el(doc, 'span', 'd');
  const day = [s.date, s.place].filter((p) => p !== null).join(' · ');
  if (day !== '') said.append(el(doc, 'span', '', day));
  if (s.feast !== null) said.append(el(doc, 'span', 'feast', s.feast));
  return [el(doc, 'b', 'no', s.number), said];
}

export function row(doc: Document, save: SaveInfo, asking: boolean, hands: RowHands): HTMLElement {
  const item = el(doc, 'li', `pinned${asking ? ' asking' : ''}`);
  if (asking) {
    item.append(el(doc, 'b', 'no', removeAsk(save.number)), el(doc, 'div', 'acts',
      pb(doc, SAVES.keep, () => hands.keep(), false, 'keep'), pb(doc, SAVES.remove, () => hands.remove(save), true)));
    return item;
  }
  const open = pb(doc, SAVES.open, () => hands.open(save), true);
  open.setAttribute('aria-label', `${SAVES.open} ${number(save.number)}`);
  const ask = pb(doc, SAVES.remove, () => hands.ask(save), false, 'ask');
  ask.setAttribute('aria-label', `${SAVES.remove} ${number(save.number)}`);
  ask.dataset['save'] = String(save.save_id);
  item.append(...facts(doc, save), el(doc, 'div', 'acts', open, ask));
  return item;
}
