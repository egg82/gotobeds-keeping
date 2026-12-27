// A lot on the cart, in the supplies sheet: its card, laid out as the herb bed's ("Salt, one bag", what it brings, what it costs
// one of, "Takes 1 h", then Buy) and the prompt Buy opens, which asks what goes up to Coldhythe for it and sends the one the
// player picks. The server lists what it takes and what the shop holds of each; the page only draws it.
import type { HoldingView, PayView, SourcingView } from '../../api';
import { sprite } from '../art';
import { el } from '../dom';
import { figureEl } from '../figure';
import { takesFigure } from '../facts';
import { itemBlock, pair, type Send } from '../talk/choices';
import { labelText, usedText } from '../talk/holdings';
import { countText, heldForText } from './rows';
import { actionButton } from '../../actions/vocabulary';

export const PAY_PROMPT = 'What goes up to Coldhythe for it?';
/** Under the prompt when there is more than one: the payments buy the same lot, so the pick is what the shop keeps. */
export const PAY_SAME = 'Any one of these buys it. Give the one you can best spare.';

function payItem(doc: Document, pay: PayView): HTMLElement {
  const block = el(doc, 'span', 'item', el(doc, 'span', 'what', pay.name));
  block.append(el(doc, 'span', 'hold', `Stock ${pay.held}`));
  return block;
}

export function lotCard(doc: Document, view: SourcingView, buy: () => void): HTMLElement {
  const held = (id: string): HoldingView | undefined => view.holdings.find((h) => h.id === id);
  const brings = view.brings.map((b) => itemBlock(doc, held(b.ingredient.id),
    b.ingredient.icon === null ? null : sprite(doc, 'icons', b.ingredient.icon, 'icon grade', 'var(--su)'),
    `${b.ingredient.name}${countText(b.count)}`));
  const go = view.bought ? el(doc, 'p', 'bought', 'Bought today.') : actionButton(doc, 'bring_in', { sourcing: view.id, verb: view.verb }, 'obj make-go', view.takeable || view.held_back ? () => buy() : null);
  if (!view.bought) go.setAttribute('aria-label', `Buy ${view.name}`);
  const box = el(doc, 'li', 'recipe source-card lot-card', el(doc, 'b', 'makes', view.name));
  box.append(pair(doc, 'Brings', ...brings), pair(doc, 'Costs one', ...view.pays.map((p) => payItem(doc, p))),
    figureEl(doc, takesFigure(view.hours), 'cost'), go);
  return box;
}

/** The prompt that replaces the cards while the player picks a payment: each thing the shop holds that the lot takes, what
 * it is for, and under one an open promise needs, whose it is. */
export function payPrompt(doc: Document, view: SourcingView, send: Send): HTMLElement {
  const choices = view.pays.filter((p) => p.held > 0).map((p) => {
    const holding = view.holdings.find((h) => h.id === p.id);
    const uses = holding === undefined ? null : usedText(holding) ?? labelText(holding);
    const needed = heldForText(view.held_for.filter((h) => h.item.id === p.id));
    return actionButton(doc, 'pay_with', { name: p.name, sourcing: view.id }, 'obj choice', (b) => send('source', { sourcing: view.id, pays: p.id }, b),
      el(doc, 'span', 'hold', `Stock ${p.held}`), ...(uses === null ? [] : [el(doc, 'span', 'used', uses)]), ...(needed === null ? [] : [el(doc, 'span', 'owed', needed)]));
  });
  return el(doc, 'li', 'recipe source-card pay-prompt', el(doc, 'b', 'makes', view.name), el(doc, 'p', 'ask', PAY_PROMPT), ...(choices.length > 1 ? [el(doc, 'p', 'same', PAY_SAME)] : []),
    el(doc, 'div', 'choices pay-choices', ...choices));
}
