// What the player may do about the beat at the counter, once its lines are read, by the beat's kind (a field): take or
// let go a trade, put a diagnosis off, take one of an ask's picks, carry on from a scene. A trade shows its hours before the button that spends them,
// and its take is offered only when the API says the trade is `takeable` now. A refusal that does come back shakes the
// control and says nothing.
import type { CounterView, HoldingView } from '../../api';
import { sprite } from '../art';
import { el } from '../dom';
import { takesText } from '../facts';
import { holdsText, labelText, owedTexts, usedText } from './holdings';
import { sealedText } from '../room/assessor';

/** `control` is the button that was tapped, so a refusal can shake it. */
export type Send = (kind: string, payload: Record<string, string>, control: HTMLElement) => void;

/** One choice: what it says, and what it does. */
export type Spec = { label: string; command: { kind: string; payload: Record<string, string> } };

/** The choices for the beat at the counter, by its kind. A trade the shop cannot take now offers only letting it go; an
 * ask offers its picks alone, in order, as the API lists them, or only letting it go when the seal leaves none. */
export function choiceSpecs(visit: CounterView): Spec[] {
  const next = (label: string): Spec => ({ label, command: { kind: 'next', payload: {} } });
  if (visit.kind === 'trade') {
    const take: Spec = { label: 'Take the trade', command: { kind: 'trade', payload: { visit: visit.beat } } };
    return visit.trade?.takeable === true ? [take, next('Let them go')] : [next('Let them go')];
  }
  if (visit.kind === 'ask') {
    const picks = (visit.picks ?? []).map((p) => ({ label: p.name, command: { kind: 'choose', payload: { visit: visit.beat, pick: p.pick } } }));
    return picks.length > 0 ? picks : [next('Let them go')];
  }
  return [next(visit.kind === 'diagnosis' ? 'Not now' : 'Continue')];
}

function drawChoice(doc: Document, spec: Spec, send: Send): HTMLButtonElement {
  const b = el(doc, 'button', 'obj choice', spec.label);
  b.type = 'button';
  b.addEventListener('click', () => send(spec.command.kind, spec.command.payload, b));
  return b;
}

/** A wait the scene at the counter offers: it opens a sheet showing what passes before anything is sent. */
export type Offer = { label: string; open: () => void };

/** The choice buttons (a scene's offered wait first), and the shop's one plain line when something was refused. Empty
 * until the lines are read. */
export function drawChoices(doc: Document, visit: CounterView | null, ready: boolean, message: string | null, send: Send,
  offer: Offer | null = null): HTMLElement {
  const box = el(doc, 'div', 'choices');
  if (message !== null) {
    const line = el(doc, 'p', 'shop-line', message);
    line.setAttribute('role', 'status');
    box.append(line);
  }
  if (!ready || visit === null) return box;
  if (visit.sealed_until !== null) box.append(el(doc, 'p', 'shop-line sealed', sealedText(visit.sealed_until)));
  if (offer !== null) {
    const b = el(doc, 'button', 'obj choice wait-offer', offer.label);
    b.type = 'button';
    b.addEventListener('click', () => offer.open());
    box.append(b);
  }
  box.append(...choiceSpecs(visit).map((spec) => drawChoice(doc, spec, send)));
  return box;
}

export function pair(doc: Document, key: string, ...value: Node[]): HTMLElement {
  return el(doc, 'div', 'pair', el(doc, 'span', 'k', key), el(doc, 'span', 'v', ...value));
}

/** One thing a command moves: its name and icon, what the shop holds of it now and after, what it is for, and owed warnings. */
export function itemBlock(doc: Document, holding: HoldingView | undefined, icon: Node | null, name: string): HTMLElement {
  const block = el(doc, 'span', 'item');
  block.append(el(doc, 'span', 'what', ...(icon === null ? [] : [icon]), name));
  if (holding === undefined) return block;
  block.append(el(doc, 'span', 'hold', holdsText(holding)));
  const used = usedText(holding);
  if (used !== null) block.append(el(doc, 'span', 'used', used));
  const label = labelText(holding);
  if (label !== null) block.append(el(doc, 'span', 'used', label));
  block.append(...owedTexts(holding).map((t) => el(doc, 'span', 'owed', t)));
  return block;
}

function tradeCard(doc: Document, trade: NonNullable<CounterView['trade']>): HTMLElement {
  const card = el(doc, 'div', 'case-slot trade-card');
  const held = (id: string): HoldingView | undefined => trade.holdings.find((h) => h.id === id);
  const gives = trade.offers.map((o) =>
    itemBlock(doc, held(o.id), o.icon === null ? null : sprite(doc, 'icons', o.icon, 'icon grade', 'var(--su)'), o.name));
  const wants = trade.wants.map((w) => itemBlock(doc, held(w.id), null, w.name));
  card.append(
    pair(doc, 'Offers', ...gives), pair(doc, 'Wants', ...wants),
    el(doc, 'b', 'cost', takesText(trade.hours)),
  );
  return card;
}

/** The card on the counter top beside the buttons: a trade's terms, or the diagnosis's slot, which opens the case. */
export function drawWork(doc: Document, visit: CounterView | null, ready: boolean, openCase: (control: HTMLElement) => void): HTMLElement {
  if (visit === null || !ready) return el(doc, 'div', 'case-slot none');
  if (visit.kind === 'trade' && visit.trade !== null) return tradeCard(doc, visit.trade);
  if (visit.kind !== 'diagnosis') return el(doc, 'div', 'case-slot none');
  const slot = el(doc, 'button', 'case-slot diagnosis-slot', el(doc, 'b', '', 'The case'), el(doc, 'span', 'k', 'Open it'));
  slot.type = 'button';
  slot.dataset['case'] = visit.case ?? '';
  slot.addEventListener('click', () => openCase(slot));
  return slot;
}
