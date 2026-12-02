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

/** A control for `action`. `key` names it so focus can come back to it when the surface is redrawn. */
export function control(
  doc: Document, ui: Ui, action: Action, key: string, className: string, ...children: (Node | string)[]
): HTMLButtonElement {
  const classes = `obj ${className}${isTarget(ui.hand, action) ? ' target' : ''}`;
  if (!allows(ui.hand, action)) {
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
