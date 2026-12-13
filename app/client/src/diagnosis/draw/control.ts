// What every drawn control of the work surface shares: whether it may act now, and whether it is the one that glows.
// Allowed controls are real buttons; the rest are drawn dimmed and answer a tap with a shake and no words.
import type { CaseView } from '../../api';
import { el, inert } from '../../counter/dom';
import { sameAction, type Action, type Step } from '../guide/engine';
import { complete, type Plan, type Reading } from '../reading';

export interface Ui {
  table: CaseView;
  plan: Plan;
  reading: Reading;
  /** The guided step now current, or null (unguided, or the walk-through). */
  step: Step | null;
  guided: boolean;
  /** The work is committed: nothing acts but the way back. */
  locked: boolean;
  /** The condition and remedy of the last commit, which fizzled; null once the plan changes, and before any fizzle. */
  fizzled: { condition: string; remedy: string } | null;
  act(action: Action, control: HTMLElement): void;
}

/** True when the surface lets this action through: anything when unguided, only the step's action when guided. */
export function allows(ui: Ui, action: Action): boolean {
  if (ui.locked || (action.kind === 'commit' && !complete(ui.plan))) return false;
  return ui.guided ? ui.step !== null && sameAction(ui.step.act, action) : true;
}

/** A control for `action`. `key` names it so focus can come back to it when the surface is redrawn. */
export function control(
  doc: Document, ui: Ui, action: Action, key: string, className: string, ...children: (Node | string)[]
): HTMLButtonElement {
  const target = ui.step !== null && !ui.locked && sameAction(ui.step.act, action);
  const classes = `obj ${className}${target ? ' target' : ''}`;
  if (!allows(ui, action)) {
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
