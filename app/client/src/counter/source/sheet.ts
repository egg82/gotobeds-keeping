// The supplies sheet, laid over the counter: a card per way of bringing stock in that comes now, each stating what it
// brings (and when, for a forager's basket), what it takes in kind and what the shop holds of each now and after, then
// its hours, before the one button that does it. One the rules refuse now keeps its card, and its button shakes. Closed by its button or Escape.
import './source.css';
import type { HoldingView, Screen, SourcingView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { sprite } from '../art';
import { el } from '../dom';
import { figureEl } from '../figure';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import { itemBlock, pair, type Send } from '../talk/choices';
import { clippedText, countText, heldForText, sourceRowOf, NOT_PICKED_TEXT } from './rows';
import { actionButton, sheetOf } from '../../actions/vocabulary';
import { lotCard, payPrompt } from './lot';

export function card(doc: Document, view: SourcingView, send: Send): HTMLElement {
  const row = sourceRowOf(view);
  const held = (id: string): HoldingView | undefined => view.holdings.find((h) => h.id === id);
  const brings = view.brings.map((b) => {
    const block = itemBlock(doc, held(b.ingredient.id),
      b.ingredient.icon === null ? null : sprite(doc, 'icons', b.ingredient.icon, 'icon grade', 'var(--su)'),
      `${b.ingredient.name}${b.count === 0 ? '' : countText(b.count)}`);
    if (b.count === 0) block.append(el(doc, 'span', 'used', NOT_PICKED_TEXT));
    return block;
  });
  const clipped = clippedText(view);
  const go = actionButton(doc, 'bring_in', { sourcing: row.command.payload.sourcing, verb: view.verb }, 'obj make-go', row.takeable ? (b) => send(row.command.kind, row.command.payload, b) : null);
  go.setAttribute('aria-label', `${view.verb}: ${row.name}`);
  const box = el(doc, 'li', 'recipe source-card', el(doc, 'b', 'makes', row.name));
  if (row.when !== null) box.append(el(doc, 'span', 'when', row.when));
  if (view.tended_this_week !== true) box.append(pair(doc, 'Brings', ...brings));
  for (const line of clipped) box.append(el(doc, 'span', 'when', line));
  if (view.wants.length > 0) box.append(pair(doc, 'Takes one', ...view.wants.map((w) => itemBlock(doc, held(w.id), null, w.name))));
  if (view.held_back) {
    for (const w of view.wants) {
      const needed = heldForText(view.held_for.filter((h) => h.item.id === w.id), w.name);
      if (needed !== null) box.append(el(doc, 'span', 'owed', needed));
    }
  }
  box.append(figureEl(doc, row.cost, 'cost'), go);
  return box;
}

export class SourceSheet implements PageState {
  trace() { return { screen: 'source' }; }
  keep(): Screen { return { screen: 'source' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  /** The lot whose payment is being picked, or null while the cards show. */
  private paying: string | null = null;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const sheet = sheetOf(el(doc, 'div', 'sheet make-sheet source-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Supplies'), close)));
    sheet.append(this.cards(doc));
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
  }

  private cards(doc: Document): HTMLElement {
    const paying = this.counter.sourcing.find((view) => view.id === this.paying);
    const list = el(doc, 'ul', 'recipes', ...(paying !== undefined ? [payPrompt(doc, paying, this.send)] : this.counter.sourcing.map((view) => view.lot
      ? lotCard(doc, view, () => this.pay(doc, view.id)) : card(doc, view, this.send))));
    list.setAttribute('aria-label', 'Supplies');
    return list;
  }

  private pay(doc: Document, lot: string): void {
    this.paying = lot;
    const old = doc.querySelector('.source-sheet .recipes');
    old?.replaceWith(this.cards(doc));
    doc.querySelector<HTMLElement>('.source-sheet .pay-choices .choice')?.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
