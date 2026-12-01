// The jar shelf as a sheet laid over the back room: opened from the edge shelf, closed by its button or Escape. It reads
// the account's shelf (all its saves), costs nothing and sends no command.
import '../counter/counter.css';
import '../counter/book.css';
import './jars.css';
import { getJars } from '../api';
import { el } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import { DOWN_LINE } from '../counter/talk/play';
import type { PageState, StateStack } from '../shell/stack';
import { drawShelf } from './draw';

export class JarSheet implements PageState {
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private open = false;

  constructor(private readonly stack: StateStack, private readonly fetcher: typeof fetch = fetch) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.open = true;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = el(doc, 'button', 'obj close', 'Close');
    close.type = 'button';
    close.addEventListener('click', () => this.stack.pop());
    const sheet = el(doc, 'div', 'sheet jar-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Jar shelf'), close), el(doc, 'div'));
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-label', 'Jar shelf');
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
    void this.load(doc, sheet);
  }

  private async load(doc: Document, sheet: HTMLElement): Promise<void> {
    const answer = await getJars(this.fetcher);
    if (!this.open) return;
    sheet.lastElementChild?.replaceWith(answer.ok ? drawShelf(doc, answer.value) : el(doc, 'p', 'notice', DOWN_LINE));
  }

  exit(): void {
    this.open = false;
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
