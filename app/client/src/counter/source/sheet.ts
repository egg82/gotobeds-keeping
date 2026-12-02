// The supplies sheet, laid over the counter: a card per way of bringing stock in that comes now, each stating what it
// brings (and when, for a forager's basket), what it takes in kind and what the shop holds of each now and after, then
// its hours, before the one button that does it. One the rules refuse now keeps its card, and its button shakes. Closed by its button or Escape.
import './source.css';
import type { HoldingView, SourcingView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { sprite } from '../art';
import { el, inert } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import { itemBlock, pair, type Send } from '../talk/choices';
import { countText, sourceRowOf } from './rows';

function card(doc: Document, view: SourcingView, send: Send): HTMLElement {
  const row = sourceRowOf(view);
  const held = (id: string): HoldingView | undefined => view.holdings.find((h) => h.id === id);
  const brings = view.brings.map((b) => itemBlock(doc, held(b.ingredient.id),
    b.ingredient.icon === null ? null : sprite(doc, 'icons', b.ingredient.icon, 'icon grade', 'var(--su)'),
    `${b.ingredient.name}${countText(b.count)}`));
  const go = row.takeable ? el(doc, 'button', 'obj make-go', 'Do it') : inert(doc, 'obj make-go', 'Do it');
  go.type = 'button';
  go.setAttribute('aria-label', row.name);
  if (row.takeable) go.addEventListener('click', () => send(row.command.kind, row.command.payload, go));
  const box = el(doc, 'li', 'recipe source-card', el(doc, 'b', 'makes', row.name));
  if (row.when !== null) box.append(el(doc, 'span', 'when', row.when));
  box.append(pair(doc, 'Brings', ...brings));
  if (view.wants.length > 0) box.append(pair(doc, 'Takes one', ...view.wants.map((w) => itemBlock(doc, held(w.id), null, w.name))));
  box.append(el(doc, 'b', 'cost', row.cost), go);
  return box;
}

export class SourceSheet implements PageState {
  trace() { return { screen: 'source' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = el(doc, 'button', 'obj close', 'Close');
    close.type = 'button';
    close.addEventListener('click', () => this.stack.pop());
    const list = el(doc, 'ul', 'recipes', ...this.counter.sourcing.map((view) => card(doc, view, this.send)));
    list.setAttribute('aria-label', 'Supplies');
    const sheet = el(doc, 'div', 'sheet make-sheet source-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Supplies'), close));
    sheet.append(list);
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
