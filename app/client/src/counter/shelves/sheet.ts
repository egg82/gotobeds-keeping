// The arranging shelves, laid over the counter: each shelf a row of jars on a board, each jar's label crossed by a
// piece of Ebba's pencil line. Tap a jar to lift it and another to swap the two. Moving a jar sends nothing and nothing
// can go wrong; once the line runs unbroken, a shelf that holds a clue shows it under the board (the API's `clue`) and,
// the first time, tells the server it was seen (`find_clue`, which writes the grimoire entry). The first tap on any
// jar shows the shelves' step (the API's `tidy`) and tells the server it was shown (`introduce`). The order is kept for
// the rest of the page session, and in the save's place while the sheet is open. Closed by its button or Escape.
import './shelves.css';
import type { JarView, LineView, Screen, ShelfView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { sprite } from '../art';
import { el } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import { arranged, inOrder, meets, stroke, swap } from './order';
import { actionButton, sheetOf } from '../../actions/vocabulary';
import type { Payload } from '../talk/choices';

/** How the shelves work, on the sheet whenever it is open: the step's own line is said once, and may be passed before the
 * sheet is ever opened. */
export const HOW = "Tap a jar, then another, to swap them. When every jar is in its place, Ebba's pencil line runs unbroken across the labels.";

const SVG = 'http://www.w3.org/2000/svg';
const kept = new Map<string, string[]>();
/** The clues the server has taken from this page session, so a shelf put out of order and back tells it once. */
const told = new Set<string>();

function pencil(doc: Document, mark: number, count: number): SVGSVGElement {
  const { from, to } = stroke(mark, count);
  const svg = doc.createElementNS(SVG, 'svg');
  svg.setAttribute('viewBox', '0 0 100 100');
  svg.setAttribute('preserveAspectRatio', 'none');
  svg.setAttribute('class', 'pencil');
  svg.setAttribute('aria-hidden', 'true');
  const line = doc.createElementNS(SVG, 'line');
  for (const [k, v] of [['x1', '-2'], ['y1', String(from)], ['x2', '102'], ['y2', String(to)]] as const) line.setAttribute(k, v);
  svg.append(line);
  return svg;
}

/** The small pencil tick where two neighbouring labels' pieces meet, on the right-hand label's left edge. */
function join(doc: Document, mark: number, count: number): HTMLElement {
  const tick = el(doc, 'span', 'join');
  tick.style.setProperty('top', `${stroke(mark, count).from}%`);
  tick.setAttribute('aria-hidden', 'true');
  return tick;
}

function clueSlip(doc: Document, lines: LineView[]): HTMLElement {
  const slip = el(doc, 'div', 'slip shelf-clue', ...lines.map((l) => el(doc, 'p', 'line', l.spans.map((s) => s.text).join(''))));
  slip.setAttribute('role', 'status');
  return slip;
}

class ShelfRow {
  private jars: JarView[];
  lifted: number | null;
  readonly node: HTMLElement;

  /** `lifted`: the place of the jar a reload found lifted on this shelf, if any. */
  constructor(private readonly doc: Document, readonly shelf: ShelfView, private readonly key: string,
    private readonly found: (shelf: string, played: () => void) => void, private readonly moved: () => void, lifted: number | null) {
    this.jars = arranged(shelf.jars, kept.get(key));
    this.lifted = lifted !== null && lifted < this.jars.length ? lifted : null;
    this.node = el(doc, 'section', 'shelf-unit');
    this.node.setAttribute('aria-label', shelf.name);
    this.draw(null);
  }

  private tap(i: number): void {
    if (this.lifted === null) this.lifted = i;
    else {
      if (this.lifted !== i) this.jars = swap(this.jars, this.lifted, i);
      this.lifted = null;
      kept.set(this.key, this.jars.map((j) => j.id));
    }
    this.moved();
    this.draw(i);
  }

  private jar(jar: JarView, i: number): HTMLButtonElement {
    const tag = el(this.doc, 'span', 'jar-tag', el(this.doc, 'span', 'name ebba', jar.label));
    tag.append(pencil(this.doc, jar.mark, this.jars.length));
    const before = this.jars[i - 1];
    const joined = before !== undefined && meets(before, jar);
    if (joined) tag.append(join(this.doc, jar.mark, this.jars.length));
    const b = el(this.doc, 'button', 'jar', sprite(this.doc, 'icons', jar.icon, 'icon grade', 'calc(var(--su) * 2)'), tag);
    b.type = 'button';
    b.dataset['control'] = 'jar';
    b.setAttribute('aria-pressed', String(this.lifted === i));
    b.setAttribute('aria-label', `${jar.label}, its pencil mark at ${jar.mark + 1} of ${this.jars.length}${joined ? ', joined to the jar before' : ''}`);
    b.addEventListener('click', () => this.tap(i));
    return b;
  }

  private draw(focus: number | null): void {
    const done = inOrder(this.jars);
    const row = el(this.doc, 'div', done ? 'shelf-row in-order' : 'shelf-row', ...this.jars.map((j, i) => this.jar(j, i)));
    this.node.replaceChildren(el(this.doc, 'b', 'shelf-name', this.shelf.name), row);
    if (done && this.shelf.clue.length > 0) {
      this.node.append(clueSlip(this.doc, this.shelf.clue));
      if (!this.shelf.found && !told.has(this.key)) this.found(this.shelf.id, () => told.add(this.key));
    }
    if (focus !== null) row.querySelectorAll<HTMLElement>('.jar')[focus]?.focus();
  }
}

export class ShelvesSheet implements PageState {
  trace() { return { screen: 'shelves' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  private rows: ShelfRow[] = [];
  private tidied = false;
  private note: HTMLElement | undefined;

  /** `record`: sends a command the sheet's own taps cause, without redrawing the counter, so the sheet stays open.
   * `orders` and `lifted`: each shelf's jars and the jar in hand as a reload found them; a shelf whose jars no longer
   * match is found as it is. */
  constructor(private readonly stack: StateStack, private readonly counter: Counter,
    private readonly record: (kind: string, payload: Payload, then?: (played: boolean) => void) => void,
    orders: Readonly<Record<string, string[]>> = {}, private readonly lifted: { shelf: string; at: number } | null = null) {
    for (const shelf of counter.shelves) {
      const order = orders[shelf.id];
      if (order !== undefined) kept.set(this.key(shelf.id), order);
    }
  }

  private found = (shelf: string, played: () => void): void => this.record('find_clue', { shelf }, (ok) => { if (ok) played(); });

  /** The first tap on a jar: the shelves' step says why, once, and the server is told it was shown. */
  private tidy(): void {
    const step = this.counter.introductions.tidy;
    if (this.tidied || step === null || this.note === undefined) return;
    this.tidied = true;
    this.note.append(el(this.note.ownerDocument, 'p', 'intro-line', step.line));
    this.record('introduce', { intro: step.id });
  }

  private key(shelf: string): string {
    return `${this.counter.saveId}:${shelf}`;
  }

  keep(): Screen {
    const orders: Record<string, string[]> = {};
    for (const shelf of this.counter.shelves) {
      const order = kept.get(this.key(shelf.id));
      if (order !== undefined) orders[shelf.id] = order;
    }
    const row = this.rows.find((r) => r.lifted !== null);
    return { screen: 'shelves', orders, lifted: row === undefined ? null : { shelf: row.shelf.id, at: row.lifted ?? 0 } };
  }

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const lifted = (shelf: string): number | null => (this.lifted?.shelf === shelf ? this.lifted.at : null);
    this.rows = this.counter.shelves.map((s) => new ShelfRow(doc, s, this.key(s.id), this.found, () => { this.stack.kept(); this.tidy(); }, lifted(s.id)));
    const rows = this.rows.map((r) => r.node);
    this.note = el(doc, 'div', 'intro-step');
    this.note.setAttribute('role', 'status');
    layer.append(sheetOf(el(doc, 'div', 'sheet shelves-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Shelves'), close), el(doc, 'p', 'how', HOW), this.note, ...rows)));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
