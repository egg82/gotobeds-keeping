// The guide's words: the current step and how far along it is, or the one closing line with the way back.
import { el } from '../../counter/dom';
import type { Script } from '../guide/engine';
import type { Ui } from './control';

function pips(doc: Document, total: number, at: number): HTMLElement {
  const row = el(doc, 'span', 'pips');
  row.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < total; i++) row.append(el(doc, 'i', i < at ? 'on' : i === at ? 'now' : ''));
  return row;
}

/** The step the player is on, with its pips. */
export function drawStep(doc: Document, script: Script, ui: Ui): HTMLElement {
  const at = ui.step === null ? script.steps.length : script.steps.indexOf(ui.step);
  const box = el(doc, 'div', 'dx-guide', el(doc, 'p', 'now', ui.step?.do ?? ''), el(doc, 'p', 'reason', ui.step?.why ?? ''),
    pips(doc, script.steps.length, at));
  box.setAttribute('role', 'status');
  return box;
}

/** After the commit: the closing line, and the one control that goes back to the counter. */
export function drawDone(doc: Document, script: Script, back: () => void): HTMLElement {
  const go = el(doc, 'button', 'obj target leave', 'Back to the counter');
  go.type = 'button';
  go.dataset['key'] = 'leave';
  go.addEventListener('click', back);
  const box = el(doc, 'div', 'dx-guide done', el(doc, 'p', 'now', script.done), go);
  box.setAttribute('role', 'status');
  return box;
}
