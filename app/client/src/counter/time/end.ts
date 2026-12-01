// The confirmation before a slot ends: what it lets go, then the one button that does it. "Not yet" is first in reach and
// takes the focus, so a stray Enter keeps the slot.
import type { PageState, StateStack } from '../../shell/stack';
import { el } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { letGoLines } from './letgo';

export class EndSheet implements PageState {
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    const slot = this.counter.slot.label.toLowerCase();
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const keep = el(doc, 'button', 'obj', 'Not yet');
    keep.type = 'button';
    keep.addEventListener('click', () => this.stack.pop());
    const end = el(doc, 'button', 'obj end-go', `End ${slot}`);
    end.type = 'button';
    end.addEventListener('click', () => this.send('end_slot', {}, end));
    const lines = el(doc, 'ul', 'let-go', ...letGoLines(this.counter).map((line) => el(doc, 'li', '', line)));
    layer.append(el(doc, 'div', 'sheet end-sheet', el(doc, 'b', 'sheet-title', `End the ${slot}?`), lines, el(doc, 'div', 'wait-foot', keep, end)));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    keep.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
