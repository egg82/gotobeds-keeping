// What every drawn control of the bottle surface shares, as threading's do (threading/draw/control.ts): allowed controls
// are real buttons, the rest are drawn dimmed and answer a tap with a shake and no words.
import type { BottleView } from '../../api';
import { el, inert } from '../../counter/dom';
import { allows, isTarget, type Action, type Hand } from '../guide';

export interface Ui {
  table: BottleView;
  hand: Hand;
  /** What the shop holds of each stock item a layer can use up, by id. */
  held: Record<string, number>;
  act(action: Action, control: HTMLElement): void;
}

/** Whether the shop holds none of the stock item a layer uses up (`ingredient`). */
export function short(ui: Ui, ingredient: string | null): boolean {
  return ingredient !== null && (ui.held[ingredient] ?? 0) === 0;
}

/** What keeps a bottle that reads answered from being sealed: the name of a layer the player put in that the shop holds
 * none of (a laid layer uses none), or null. Null too wherever the surface does not say a bottle is right. */
export function missing(ui: Ui): string | null {
  const { plan, laid, reading, guided } = ui.hand;
  if (reading.status !== 'answered' || (ui.table.everyday && !guided)) return null;
  const item = ui.table.items.find((i) => plan.slice(laid).includes(i.id) && short(ui, i.ingredient));
  return item === undefined ? null : item.name.toLowerCase();
}

/** A control for `action`. `key` names it so focus can come back to it when the surface is redrawn. */
export function control(
  doc: Document, ui: Ui, action: Action, key: string, className: string, ...children: (Node | string)[]
): HTMLButtonElement {
  const classes = `obj ${className}${isTarget(ui.hand, action) ? ' target' : ''}`;
  if (!allows(ui.hand, action) || (action.kind === 'seal' && missing(ui) !== null)) {
    const dead = inert(doc, classes, ...children);
    dead.dataset['key'] = key;
    dead.dataset['control'] = key;
    return dead;
  }
  const button = el(doc, 'button', classes, ...children);
  button.type = 'button';
  button.dataset['key'] = key;
  button.dataset['control'] = key;
  button.addEventListener('click', () => ui.act(action, button));
  return button;
}
