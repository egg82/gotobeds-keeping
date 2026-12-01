// One save on the shelf: a ledger standing on its plank, its slip beside it (number, in-game date, village, feast),
// and Open and Remove; Remove asks once more in the same place.
import type { SaveInfo } from '../api';
import { el } from '../counter/dom';
import { slipOf } from './model';
import { piece } from './scene';
import { button } from './stage';
import { SAVES, removeAsk } from './text';

export interface RowHands {
  open(save: SaveInfo): void;
  ask(save: SaveInfo): void;
  keep(): void;
  remove(save: SaveInfo): void;
}

function slip(doc: Document, save: SaveInfo): HTMLElement {
  const s = slipOf(save);
  const node = el(doc, 'div', 'slip', el(doc, 'b', 'no', s.number));
  for (const [cls, value] of [['date', s.date], ['place', s.place], ['feast', s.feast]] as const) {
    if (value !== null) node.append(el(doc, 'span', cls, value));
  }
  return node;
}

export function row(doc: Document, save: SaveInfo, asking: boolean, hands: RowHands): HTMLElement {
  const ledger = piece(doc, 'props', 'book_closed', 'var(--cu)', 'grade');
  const item = el(doc, 'li', `ledger-row${asking ? ' asking' : ''}`, ledger);
  if (asking) {
    const keep = button(doc, 'keep', () => hands.keep(), SAVES.keep);
    item.append(
      el(doc, 'div', 'slip', el(doc, 'b', 'no', removeAsk(save.number))),
      el(doc, 'div', 'row-actions', keep, button(doc, 'remove', () => hands.remove(save), SAVES.remove)),
    );
    return item;
  }
  item.append(
    slip(doc, save),
    el(doc, 'div', 'row-actions', button(doc, 'open', () => hands.open(save), SAVES.open), button(doc, 'ask', () => hands.ask(save), SAVES.remove)),
  );
  return item;
}
