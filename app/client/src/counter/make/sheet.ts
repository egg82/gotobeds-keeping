// The mortar's sheet, laid over the counter: a card per recipe the API says can be made now, each stating what it uses
// and its hours before the one button that makes it. Closed by its button or Escape; a make that lands redraws the counter.
import './make.css';
import type { PageState, StateStack } from '../../shell/stack';
import { sprite } from '../art';
import { el } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { rowOf, type Row } from './rows';

function card(doc: Document, row: Row, send: Send): HTMLElement {
  const uses = row.uses.map((use) =>
    el(doc, 'span', 'item', use.icon === null ? '' : sprite(doc, 'icons', use.icon, 'icon grade', 'var(--su)'), use.text));
  const make = el(doc, 'button', 'obj make-go', 'Make');
  make.type = 'button';
  make.setAttribute('aria-label', `Make ${row.makes.toLowerCase()}`);
  make.addEventListener('click', () => send(row.command.kind, row.command.payload, make));
  const pair = el(doc, 'div', 'pair', el(doc, 'span', 'k', 'Uses'), el(doc, 'span', 'v', ...uses));
  return el(doc, 'li', 'recipe', el(doc, 'b', 'makes', row.makes), pair, el(doc, 'b', 'cost', row.cost), make);
}

export class MakeSheet implements PageState {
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
    const cards = this.counter.recipes.map((recipe) => card(doc, rowOf(recipe), this.send));
    const list = el(doc, 'ul', 'recipes', ...cards);
    list.setAttribute('aria-label', 'Recipes');
    layer.append(el(doc, 'div', 'sheet make-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Mortar'), close), list));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
