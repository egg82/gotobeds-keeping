// The jar shelf as a sheet laid over the back room or the saves board, closed by its button or Escape. It reads the
// account's shelf (all its saves), marks the newly lit jars it showed as seen, and sends no game command.
import '../counter/counter.css';
import '../counter/book.css';
import './jars.css';
import { getJars, seeJars, type Screen } from '../api';
import { el } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import { DOWN_LINE } from '../counter/talk/play';
import type { PageState, StateStack } from '../shell/stack';
import { drawShelf } from './draw';
import { actionButton, sheetOf } from '../actions/vocabulary';

export class JarSheet implements PageState {
  trace() { return { screen: 'jars' }; }
  keep(): Screen { return { screen: 'jars' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private open = false;

  /** `seen` runs once the jars shown are marked seen (the back room clears its glint). */
  constructor(private readonly stack: StateStack, private readonly seen: () => void = () => {},
    private readonly fetcher: typeof fetch = fetch) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.open = true;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const sheet = sheetOf(el(doc, 'div', 'sheet ach-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Jar shelf'), close), el(doc, 'div')));
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-label', 'Jar shelf');
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape' && this.stack.top() === this) this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
    void this.load(doc, sheet);
  }

  private async load(doc: Document, sheet: HTMLElement): Promise<void> {
    const answer = await getJars(this.fetcher);
    if (!this.open) return;
    sheet.lastElementChild?.replaceWith(answer.ok ? drawShelf(doc, answer.value) : el(doc, 'p', 'notice', DOWN_LINE));
    const lit = answer.ok ? answer.value.filter((j) => j.unseen).map((j) => j.id) : [];
    if (lit.length > 0 && (await seeJars(lit, this.fetcher)).ok) this.seen();
  }

  exit(): void {
    this.open = false;
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
