// The arranging shelves, laid over the counter: each shelf a row of jars on a board, each jar's label crossed by a
// piece of Ebba's pencil line. Tap a jar to lift it and another to swap the two. Moving a jar sends nothing and nothing
// can go wrong; once the line runs unbroken, a shelf that holds a clue shows it under the board (the API's `clue`) and,
// the first time, tells the server it was seen (`find_clue`, which writes the grimoire entry). The order is kept for
// the rest of the page session. Closed by its button or Escape.
import './shelves.css';
import type { JarView, LineView, ShelfView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { sprite } from '../art';
import { el } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import { arranged, inOrder, stroke, swap } from './order';
import { actionButton, sheetOf } from '../../actions/vocabulary';

const SVG = 'http://www.w3.org/2000/svg';
const kept = new Map<string, string[]>();
/** The clues this page session has told the server about, so a shelf put out of order and back tells it once. */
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

function clueSlip(doc: Document, lines: LineView[]): HTMLElement {
  const slip = el(doc, 'div', 'slip shelf-clue', ...lines.map((l) => el(doc, 'p', 'line', l.spans.map((s) => s.text).join(''))));
  slip.setAttribute('role', 'status');
  return slip;
}

class ShelfRow {
  private jars: JarView[];
  private lifted: number | null = null;
  readonly node: HTMLElement;

  constructor(private readonly doc: Document, private readonly shelf: ShelfView, private readonly key: string,
    private readonly found: (shelf: string) => void) {
    this.jars = arranged(shelf.jars, kept.get(key));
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
    this.draw(i);
  }

  private jar(jar: JarView, i: number): HTMLButtonElement {
    const tag = el(this.doc, 'span', 'jar-tag', el(this.doc, 'span', 'name ebba', jar.label));
    tag.append(pencil(this.doc, jar.mark, this.jars.length));
    const b = el(this.doc, 'button', 'jar', sprite(this.doc, 'icons', jar.icon, 'icon grade', 'calc(var(--su) * 2)'), tag);
    b.type = 'button';
    b.dataset['control'] = 'jar';
    b.setAttribute('aria-pressed', String(this.lifted === i));
    b.setAttribute('aria-label', `${jar.label}, its pencil mark at ${jar.mark + 1} of ${this.jars.length}`);
    b.addEventListener('click', () => this.tap(i));
    return b;
  }

  private draw(focus: number | null): void {
    const done = inOrder(this.jars);
    const row = el(this.doc, 'div', done ? 'shelf-row in-order' : 'shelf-row', ...this.jars.map((j, i) => this.jar(j, i)));
    this.node.replaceChildren(el(this.doc, 'b', 'shelf-name', this.shelf.name), row);
    if (done && this.shelf.clue.length > 0) {
      this.node.append(clueSlip(this.doc, this.shelf.clue));
      if (!this.shelf.found && !told.has(this.key)) {
        told.add(this.key);
        this.found(this.shelf.id);
      }
    }
    if (focus !== null) row.querySelectorAll<HTMLElement>('.jar')[focus]?.focus();
  }
}

export class ShelvesSheet implements PageState {
  trace() { return { screen: 'shelves' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly found: (shelf: string) => void) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const rows = this.counter.shelves.map((s) => new ShelfRow(doc, s, `${this.counter.saveId}:${s.id}`, this.found).node);
    layer.append(sheetOf(el(doc, 'div', 'sheet shelves-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Shelves'), close), ...rows)));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
