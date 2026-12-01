// The "wait for" part of the calendar sheet: a row per event the rules allow, and for the one picked the preview (the
// days that pass, what lapses) before the button that commits it. A wait the rules refuse is never offered.
import { dayText } from '../facts';
import { el } from '../dom';
import type { LedgerView, RingView } from '../../api';
import type { Send } from '../talk/choices';
import { lapseText, passText, passingText, type Option } from './waits';

function list(doc: Document, heading: string, rows: string[]): HTMLElement {
  const box = el(doc, 'div', 'wait-list', el(doc, 'b', 'k', heading));
  box.append(el(doc, 'ul', '', ...rows.map((row) => el(doc, 'li', '', row))));
  return box;
}

/** One wait's preview (the days that pass, what lapses) and its button, with "Back" before it. */
export function drawWaitDetail(
  doc: Document, option: Option, ledger: LedgerView[], wall: RingView[], send: Send, back: () => void,
): HTMLElement {
  const preview = option.preview;
  const box = el(doc, 'div', 'wait-detail');
  box.append(el(doc, 'b', 'wait-title', `${option.label} · ${dayText(preview.arrives)}`), list(doc, 'Days that pass', passText(preview)));
  const passing = passingText(preview.passing);
  if (passing.length > 0) box.append(list(doc, 'Passing', passing));
  const lapses = lapseText(preview, ledger, wall);
  box.append(lapses.length > 0 ? list(doc, 'Lapses', lapses) : el(doc, 'p', 'wait-none', 'Nothing lapses.'));
  const go = el(doc, 'button', 'obj go-wait', 'Wait');
  go.type = 'button';
  go.addEventListener('click', () => send('wait_for', { target: option.id }, go));
  const cancel = el(doc, 'button', 'obj', 'Back');
  cancel.type = 'button';
  cancel.addEventListener('click', back);
  box.append(el(doc, 'div', 'wait-foot', cancel, go));
  return box;
}

function row(doc: Document, option: Option, open: () => void): HTMLButtonElement {
  const preview = option.preview;
  const button = el(doc, 'button', 'obj wait-row', el(doc, 'b', '', option.label), el(doc, 'span', 'when', dayText(preview.arrives)));
  button.type = 'button';
  button.addEventListener('click', open);
  return button;
}

export function drawWaits(doc: Document, options: Option[], ledger: LedgerView[], wall: RingView[], send: Send): HTMLElement {
  const box = el(doc, 'section', 'waits');
  box.setAttribute('aria-label', 'Wait for');
  const showList = (): void => {
    const rows = options.map((o) => row(doc, o, () => showDetail(o)));
    box.replaceChildren(el(doc, 'b', 'k', 'Wait for'), el(doc, 'div', 'wait-rows', ...rows));
  };
  const showDetail = (option: Option): void => {
    box.replaceChildren(drawWaitDetail(doc, option, ledger, wall, send, showList));
    box.querySelector<HTMLElement>('.obj')?.focus();
  };
  showList();
  return box;
}
