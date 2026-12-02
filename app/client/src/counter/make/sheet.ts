// The mortar's sheet, laid over the counter: a card per recipe the API says can be made now, each stating what it uses
// and its hours before the one button that makes it; while the county has the recipe book, it says so and until when. Closed by its button or Escape; a make that lands redraws the counter.
// During making's guided First only the guided recipe's button acts, lit, with the step's words above the cards.
import './make.css';
import type { PageState, StateStack } from '../../shell/stack';
import { sprite } from '../art';
import { el } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { drawGuideWords, type MakeGuide } from './guide';
import { blankLabel } from './labels';
import { rowOf, type Row } from './rows';
import { bookAwayText } from '../room/assessor';
import { actionButton, sheetOf } from '../../actions/vocabulary';

/** `lit`: true for the guided recipe, false for any other while a guide runs (inert), null with no guide. */
function card(doc: Document, row: Row, send: Send, lit: boolean | null): HTMLElement {
  const uses = row.uses.map((use) =>
    el(doc, 'span', 'item', use.icon === null ? '' : sprite(doc, 'icons', use.icon, 'icon grade', 'var(--su)'), use.text));
  const make = actionButton(doc, 'make', { recipe: row.command.payload.recipe }, lit === true ? 'obj make-go target' : 'obj make-go',
    lit === false ? null : (b) => send(row.command.kind, row.command.payload, b));
  make.setAttribute('aria-label', row.forgotten ? 'Make the remedy on the blank label' : `Make ${row.makes.toLowerCase()}`);
  const pair = el(doc, 'div', 'pair', el(doc, 'span', 'k', 'Uses'), el(doc, 'span', 'v', ...uses));
  const name = row.forgotten ? blankLabel(doc) : el(doc, 'b', row.author === 'ebba' ? 'makes ebba' : 'makes', row.makes);
  return el(doc, 'li', row.forgotten ? 'recipe forgotten' : 'recipe', name, pair, el(doc, 'b', 'cost', row.cost), make);
}

export class MakeSheet implements PageState {
  trace() { return { screen: 'make' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send,
    private readonly guide: MakeGuide | null = null) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const guide = this.guide;
    const close = actionButton(doc, 'close', {}, 'obj close', guide === null ? () => this.stack.pop() : null);
    const lit = (id: string): boolean | null => (guide === null ? null : id === guide.recipe);
    const cards = this.counter.recipes.map((recipe) => card(doc, rowOf(recipe), this.send, lit(recipe.id)));
    const list = el(doc, 'ul', 'recipes', ...cards);
    list.setAttribute('aria-label', 'Recipes');
    const sheet = sheetOf(el(doc, 'div', 'sheet make-sheet', el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Mortar'), close)));
    if (guide !== null) sheet.append(drawGuideWords(doc, guide.make, 'sheet-guide'));
    const away = bookAwayText(this.counter.assessor, this.counter.blanks.forgotEbba);
    if (away !== null) sheet.append(el(doc, 'p', 'sheet-guide book-away', away));
    sheet.append(list);
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape' && guide === null) this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    (sheet.querySelector<HTMLElement>('.obj.target') ?? close).focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
