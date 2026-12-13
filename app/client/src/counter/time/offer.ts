// A wait the scene at the counter offers, as its own sheet over the counter: the days that pass and what lapses, as the
// API's preview says, then the one button that waits. "Back" or Escape keeps the scene.
import type { Screen } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { sheetOf, waitLabel } from '../../actions/vocabulary';
import { drawWaitDetail } from './wait-panel';

export class WaitOfferSheet implements PageState {
  trace() { return { screen: 'wait' }; }
  keep(): Screen { return { screen: 'wait' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    const offered = this.counter.offeredWait;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    if (offered === null) return;
    const option = { id: offered.id, label: waitLabel(offered.name), preview: offered.preview };
    const sheet = sheetOf(el(doc, 'div', 'sheet end-sheet', drawWaitDetail(doc, option, this.counter.ledger, this.counter.wall, this.counter.day.number, this.send, () => this.stack.pop())));
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    sheet.querySelector<HTMLElement>('.obj')?.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
