// What every drawn control of the threading surface shares, as diagnosis's do (diagnosis/draw/control.ts): allowed
// controls are real buttons, the rest are drawn dimmed and answer a tap with a shake and no words.
import type { ThreadingView } from '../../api';
import { el, inert } from '../../counter/dom';
import { allows, isTarget, type Action, type Hand } from '../guide';
import type { Reading } from '../reading';

export interface Ui {
  table: ThreadingView;
  hand: Hand;
  reading: Reading;
  act(action: Action, control: HTMLElement): void;
  target(action: Action): boolean;
}

export function uiOf(table: ThreadingView, hand: Hand, reading: Reading, act: Ui['act']): Ui {
  return { table, hand, reading, act, target: (action) => isTarget(hand, action) };
}

/** A control for `action`. `key` names it so focus can come back to it when the surface is redrawn. */
export function control(
  doc: Document, ui: Ui, action: Action, key: string, className: string, ...children: (Node | string)[]
): HTMLButtonElement {
  const classes = `obj ${className}${ui.target(action) ? ' target' : ''}`;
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
