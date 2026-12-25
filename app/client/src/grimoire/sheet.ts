// The grimoire as a sheet laid over the room: opened from the edge shelf, closed by its button or Escape, its pages
// turned by the arrows on screen or the arrow keys. Two facing pages on a wide screen, one on a phone (the layer's
// layout). Reading it costs nothing and sends no command; the page open is kept in the save's place.
import '../counter/counter.css';
import '../counter/book.css';
import './grimoire.css';
import { getGrimoire, type Screen } from '../api';
import { el } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import { DOWN_LINE } from '../counter/talk/play';
import type { PageState, StateStack } from '../shell/stack';
import { drawSpread } from './draw';
import { sectionsOf, turned, type At, type Section } from './model';
import { traceOpened } from '../telemetry';
import { actionButton, sheetOf } from '../actions/vocabulary';

export class GrimoireSheet implements PageState {
  trace() { return { screen: 'grimoire' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private open = false;
  private sections: Section[] = [];
  private at: At;

  /** `at`: the page a reload found open, brought inside the sections once they are read. */
  constructor(private readonly stack: StateStack, private readonly saveId: number, private readonly fetcher: typeof fetch = fetch,
    at: At = { section: 0, page: 0 }) {
    this.at = at;
  }

  keep(): Screen {
    return { screen: 'grimoire', section: this.at.section, page: this.at.page };
  }

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.open = true;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const body = el(doc, 'div', 'g-body');
    const sheet = sheetOf(el(doc, 'div', 'sheet grimoire-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Grimoire'), close), body));
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-label', 'Grimoire');
    layer.append(sheet);
    const wide = (): boolean => layer.dataset['layout'] === 'wide';
    const draw = (): void => { sheet.lastElementChild?.replaceWith(drawSpread(doc, this.sections, this.at, wide(), { go })); };
    const go = (at: At): void => {
      const section = this.sections[at.section];
      if (at.section !== this.at.section && section !== undefined) traceOpened({ screen: `grimoire.${section.id}` });
      this.at = at;
      draw();
      this.stack.kept();
    };
    this.onKey = (e) => {
      if (e.key === 'Escape') this.stack.pop();
      const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      const to = step === 0 ? null : turned(this.sections, this.at, step, wide());
      if (to !== null) go(to);
    };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
    void this.load(sheet, draw);
  }

  private async load(sheet: HTMLElement, draw: () => void): Promise<void> {
    const answer = await getGrimoire(this.saveId, this.fetcher);
    if (!this.open) return;
    if (!answer.ok) return void sheet.lastElementChild?.replaceWith(el(sheet.ownerDocument, 'p', 'notice', DOWN_LINE));
    this.sections = sectionsOf(answer.value);
    draw();
  }

  exit(): void {
    this.open = false;
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
