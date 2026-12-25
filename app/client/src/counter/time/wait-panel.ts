// The "wait for" part of the calendar sheet: a row per event the rules allow, and for the one picked the preview, asked for
// when it is opened (the days that pass, what lapses) before the button that commits it. A wait the rules refuse is never offered.
import { landsText } from '../facts';
import { el } from '../dom';
import { saidOver } from '../failed';
import { DOWN_LINE } from '../talk/play';
import type { LedgerView, RingView } from '../../api';
import type { Send } from '../talk/choices';
import { lapseList } from './lapse-list';
import { lapseText, loadDetail, passText, passingText, type Detail, type Option } from './waits';
import { actionButton } from '../../actions/vocabulary';

function list(doc: Document, heading: string, rows: string[]): HTMLElement {
  const box = el(doc, 'div', 'wait-list', el(doc, 'b', 'k', heading));
  box.append(el(doc, 'ul', '', ...rows.map((row) => el(doc, 'li', '', row))));
  return box;
}

/** One wait's preview (the days that pass, what lapses) and its button, with "Back" before it. */
export function drawWaitDetail(
  doc: Document, option: Detail, ledger: LedgerView[], wall: RingView[], today: number, send: Send, back: () => void,
): HTMLElement {
  const preview = option.preview;
  const box = el(doc, 'div', 'wait-detail');
  box.append(el(doc, 'b', 'wait-title', `${option.label} · ${landsText(preview.arrives, preview.slot, today)}`));
  if (preview.days.length > 0) box.append(list(doc, 'Days that pass', passText(preview)));
  const passing = passingText(preview.passing);
  if (passing.length > 0) box.append(list(doc, 'Passing', passing));
  const lapses = lapseText(preview, ledger, wall);
  box.append(lapses.length > 0 ? lapseList(doc, lapses) : el(doc, 'p', 'wait-none', 'Nothing lapses.'));
  const go = actionButton(doc, 'wait_go', {}, 'obj go-wait', (b) => send('wait_for', { target: option.id }, b));
  const cancel = el(doc, 'button', 'obj', 'Back');
  cancel.type = 'button';
  cancel.dataset['control'] = 'back';
  cancel.addEventListener('click', back);
  box.append(el(doc, 'div', 'wait-foot', cancel, go));
  return box;
}

function row(doc: Document, option: Option, today: number, open: () => void): HTMLButtonElement {
  return actionButton(doc, 'wait_for', { name: option.label }, 'obj wait-row', open, el(doc, 'span', 'when', landsText(option.arrives, option.slot, today)));
}

/** Which wait's preview is open (`wait`: an option's id, or null for the list), told to `moved` as it changes. */
export interface Opened {
  wait: string | null;
  moved(wait: string | null): void;
}

/** The rows, or the preview of the wait `opened` names when it is still offered. */
export function drawWaits(
  doc: Document, saveId: number, options: Option[], ledger: LedgerView[], wall: RingView[], today: number, send: Send, fetcher: typeof fetch = fetch,
  opened: Opened = { wait: null, moved: () => {} },
): HTMLElement {
  const box = el(doc, 'section', 'waits');
  box.setAttribute('aria-label', 'Wait for');
  const showList = (): void => {
    const rows = options.map((o) => row(doc, o, today, () => void showDetail(o)));
    box.replaceChildren(...(rows.length === 0 ? [] : [el(doc, 'b', 'k', 'Wait for'), el(doc, 'div', 'wait-rows', ...rows)]));
  };
  const back = (): void => {
    showList();
    opened.moved(null);
  };
  const showDetail = async (option: Option): Promise<void> => {
    const detail = await loadDetail(saveId, option, fetcher);
    if (detail === null) return void saidOver(box.querySelector<HTMLElement>('.wait-row'), undefined, DOWN_LINE);
    box.replaceChildren(drawWaitDetail(doc, detail, ledger, wall, today, send, back));
    box.querySelector<HTMLElement>('.obj')?.focus();
    opened.moved(option.id);
  };
  const start = options.find((o) => o.id === opened.wait);
  showList();
  if (start === undefined) opened.moved(null);
  else void showDetail(start);
  return box;
}
