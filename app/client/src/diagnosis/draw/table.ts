// The table: features down the side, conditions across, what the grimoire says in each cell. A pencil mark sits on the
// feature; a condition a mark disagrees with is crossed out, in its column and by the cells that clash.
import { ringFacts } from '../../backroom/facts';
import { drawRing } from '../../backroom/wall';
import { el } from '../../counter/dom';
import { shortDayText } from '../../counter/facts';
import type { FeatureView } from '../../api';
import type { Piece } from '../guide/engine';
import { control, type Ui } from './control';

const SAYS: Record<string, string> = { yes: 'Yes', no: 'No', either: 'Either' };

function isLit(ui: Ui, piece: Piece): boolean {
  return ui.step?.lights.some((p) => p.kind === piece.kind && p.id === piece.id) ?? false;
}

type Part = 'table' | 'thead' | 'tbody' | 'tr' | 'th' | 'td';

/** A part of the table with its role said outright: grid-fit.css lays the table out with flex and grid on a phone, and a browser
 * may stop announcing a table whose display is changed. */
function part<K extends Part>(doc: Document, tag: K, role: string, className: string, ...kids: (Node | string)[]): HTMLElementTagNameMap[K] {
  const node = el(doc, tag, className, ...kids);
  node.setAttribute('role', role);
  return node;
}

function featureHead(doc: Document, ui: Ui, id: string, name: string, ring: FeatureView['ring']): HTMLElement {
  const mark = ui.plan.marks[id];
  const buttons = (['yes', 'no'] as const).map((m) => {
    const b = control(doc, ui, { kind: 'mark', feature: id, mark: m }, `mark:${id}:${m}`, `mark mark-${m}`, SAYS[m] ?? m);
    b.setAttribute('aria-pressed', String(mark === m));
    b.setAttribute('aria-label', `${name}: ${SAYS[m] ?? m}`);
    if (mark === m) b.classList.add('set');
    return b;
  });
  const head = part(doc, 'th', 'rowheader', isLit(ui, { kind: 'feature', id }) ? 'feature lit' : 'feature', el(doc, 'span', 'name', name),
    ...(ring === null ? [] : [drawRing(doc, ringFacts(ring, null))]), el(doc, 'span', 'marks', ...buttons));
  head.scope = 'row';
  return head;
}

function conditionHead(doc: Document, ui: Ui, id: string, name: string): HTMLElement {
  const out = ui.reading.ruledOut[id] !== undefined;
  const classes = ['cond', out ? 'out' : '', isLit(ui, { kind: 'condition', id }) ? 'lit' : ''].filter(Boolean).join(' ');
  const pick = control(doc, ui, { kind: 'condition', id }, `condition:${id}`, `pick${ui.plan.condition === id ? ' set' : ''}`, name);
  pick.setAttribute('aria-pressed', String(ui.plan.condition === id));
  const head = part(doc, 'th', 'columnheader', classes, pick);
  head.scope = 'col';
  return head;
}

function cell(doc: Document, ui: Ui, conditionId: string, conditionName: string, featureId: string, says: string): HTMLElement {
  const clash = ui.reading.ruledOut[conditionId]?.includes(featureId) ?? false;
  const out = ui.reading.ruledOut[conditionId] !== undefined;
  const of = el(doc, 'span', 'of', conditionName);
  of.setAttribute('aria-hidden', 'true'); // the column's heading already says it to a screen reader
  const td = part(doc, 'td', 'cell', `cell says-${says}${clash ? ' clash' : ''}${out ? ' out' : ''}`, of, SAYS[says] ?? says);
  if (clash) td.setAttribute('aria-label', `${SAYS[says] ?? says}, crossed out`);
  return td;
}

export const NO_RECORD_LINE = 'Nothing is written about it yet.';

/** An evidence-only row under the grid: its name, then the case family's last record in the grimoire's hand. It has no
 * marks and no cells (the server sends `record` only for such a row, and no condition's `has` names it). */
function recordPanel(doc: Document, name: string, record: NonNullable<FeatureView['record']>): HTMLElement {
  const lead = el(doc, 'span', 'k', record.written === null ? 'Grimoire' : `Grimoire, ${shortDayText(record.written)}`);
  const body = record.asked === null ? [el(doc, 'span', 'none', NO_RECORD_LINE)]
    : [el(doc, 'span', 'words', record.asked), el(doc, 'span', 'record', ...(record.record?.lines ?? []).map((r) => el(doc, 'span', '', r)))];
  return el(doc, 'section', 'dx-record', el(doc, 'span', 'name', name), lead, ...body);
}

export function drawTable(doc: Document, ui: Ui): HTMLElement {
  const { table } = ui;
  const head = part(doc, 'tr', 'row', '', part(doc, 'td', 'cell', 'corner'), ...table.conditions.map((c) => conditionHead(doc, ui, c.id, c.name)));
  const rows = table.features.filter((f) => f.record === null).map((f) =>
    part(doc, 'tr', 'row', '', featureHead(doc, ui, f.id, f.name, f.ring), ...table.conditions.map((c) => cell(doc, ui, c.id, c.name, f.id, c.has[f.id] ?? 'either'))));
  const panels = table.features.flatMap((f) => (f.record === null ? [] : [recordPanel(doc, f.name, f.record)]));
  const grid = part(doc, 'table', 'table', 'dx-table', part(doc, 'thead', 'rowgroup', '', head), part(doc, 'tbody', 'rowgroup', '', ...rows));
  return el(doc, 'div', 'dx-table-wrap', grid, ...panels);
}

export const DILEMMA_LINE = 'In this case two answers can both be true.';

/** Whether the reading says the dilemma line: only on a case the server marks `dilemma`, once the marks leave two
 * standing. The count alone never says it, since an ordinary case read halfway also leaves two. */
export function saysDilemma(ui: Pick<Ui, 'table' | 'reading'>): boolean {
  return ui.table.dilemma && ui.reading.surviving.length === 2;
}

/** The live reading: which conditions the marks leave standing, and on a dilemma the line that says both are true.
 * Said after every step. */
export function drawReading(doc: Document, ui: Ui): HTMLElement {
  const names = ui.reading.surviving.map((id) => ui.table.conditions.find((c) => c.id === id)?.name ?? id);
  const dilemma = saysDilemma(ui) ? [el(doc, 'span', 'dilemma', DILEMMA_LINE)] : [];
  const line = el(doc, 'p', 'dx-reading', el(doc, 'span', 'k', 'Standing'), el(doc, 'b', '', names.length === 0 ? 'Nothing' : names.join(' · ')), ...dilemma);
  line.setAttribute('role', 'status');
  return line;
}
