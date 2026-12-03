// The mortar's sheet, laid over the counter: a card per recipe the API says can be made now, each stating what it uses
// and its hours before the one button that makes it; while the county has the recipe book, it says so and until when. Closed by its button or Escape; a make that lands redraws the counter.
// A recipe the API says only the hours refuse (`refused`) keeps its card, with the hours left beside its hours, and its
// Make stood down as End is (#413): greyed, its name saying why, a tap only moving the focus to the sheet's close.
// A recipe someone is owed asks who it is for: each owed commission the API lists, or the shelf. The one owed is chosen
// when there is only one (and can be changed); with two or more nothing is, and Make waits until the player picks.
// During making's guided First only the guided recipe's button acts, lit, with the step's words above the cards, and
// who it is for stays as the API chose.
import './make.css';
import type { PageState, StateStack } from '../../shell/stack';
import { sprite } from '../art';
import { el } from '../dom';
import { priceEl } from '../figure';
import { refusedName, type Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { drawGuideWords, type MakeGuide } from './guide';
import { blankLabel } from './labels';
import { makePayload, rowOf, type Row } from './rows';
import { bookAwayText } from '../room/assessor';
import { actionButton, sheetOf } from '../../actions/vocabulary';

/** Who `row` is for, as radio buttons (each owed commission, then the shelf), and the visit chosen now: `undefined`
 * until one is picked, null for the shelf. `fixed` keeps the API's choice (a guide is running). */
function forWhom(doc: Document, row: Row, fixed: boolean, picked: (aside: string | null) => void): HTMLElement {
  const box = el(doc, 'fieldset', 'for-whom', el(doc, 'legend', 'k', 'Who is it for?'));
  const name = `for-${row.command.payload.recipe}`;
  const options = [...row.owedTo.map((o) => ({ value: o.visit, text: o.who })), { value: '', text: 'The shelf' }];
  for (const option of options) {
    const input = doc.createElement('input');
    Object.assign(input, { type: 'radio', name, value: option.value, checked: option.value === row.preselected, disabled: fixed });
    input.addEventListener('change', () => picked(option.value === '' ? null : option.value));
    box.append(el(doc, 'label', 'pick', input, option.text));
  }
  return box;
}

/** `lit`: true for the guided recipe, false for any other while a guide runs (inert), null with no guide. */
function card(doc: Document, row: Row, send: Send, lit: boolean | null): HTMLElement {
  const uses = row.uses.map((use) =>
    el(doc, 'span', 'item', use.icon === null ? '' : sprite(doc, 'icons', use.icon, 'icon grade', 'var(--su)'), use.text));
  const asks = row.owedTo.length > 0;
  let aside: string | null | undefined = asks ? (row.preselected ?? undefined) : null;
  const go = (b: HTMLButtonElement): void => { if (aside !== undefined) send(row.command.kind, makePayload(row, aside), b); };
  const make = actionButton(doc, 'make', { recipe: row.command.payload.recipe }, lit === true ? 'obj make-go target' : 'obj make-go',
    lit === false ? null : row.refused !== null ? toClose : go);
  const label = row.forgotten ? 'Make the remedy on the blank label' : `Make ${row.makes.toLowerCase()}`;
  make.setAttribute('aria-label', row.refused === null ? label : refusedName(label, row.hours, row.refused));
  if (row.refused !== null) standDown(make);
  else make.disabled = aside === undefined;
  const pair = el(doc, 'div', 'pair', el(doc, 'span', 'k', 'Uses'), el(doc, 'span', 'v', ...uses));
  const name = row.forgotten ? blankLabel(doc) : el(doc, 'b', row.author === 'ebba' ? 'makes ebba' : 'makes', row.makes);
  const picked = (chosen: string | null): void => {
    aside = chosen;
    if (row.refused === null) make.disabled = false;
  };
  const who = asks ? [forWhom(doc, row, lit !== null, picked)] : [];
  return el(doc, 'li', row.forgotten ? 'recipe forgotten' : 'recipe', name, pair, ...who, priceEl(doc, row.cost, 'cost'), make);
}

/** A stood-down Make's tap: the focus moves to the sheet's close, the way back to the counter. */
function toClose(b: HTMLButtonElement): void {
  b.closest('.make-sheet')?.querySelector<HTMLElement>('[data-action="close"]')?.focus();
}

/** A make the hours refuse: greyed and still focusable, as End stands down (#413). */
function standDown(make: HTMLButtonElement): void {
  make.classList.add('greyed');
  make.dataset['stoodDown'] = '';
  make.setAttribute('aria-disabled', 'true');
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
    const cards = this.counter.recipes.map((recipe) => card(doc, rowOf(recipe, this.counter.slot), this.send, lit(recipe.id)));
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
