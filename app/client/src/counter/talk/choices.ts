// What the player may do about the beat at the counter, once its lines are read, by the beat's kind (a field): take or
// let go a trade, put a diagnosis off, take one of an ask's picks, carry on from a scene, or, once night work is
// promised, ask one of the patron's terms for it. An offer the API marks `declinable` can also be turned down. A trade shows its hours before the button that spends them,
// and its take is offered only when the API says the trade is `takeable` now. A refusal that does come back shakes the
// control and says nothing.
import type { BlankListView, CounterView, HoldingView, IdleView, TermView } from '../../api';
import { sheet } from '../../grimoire/draw';
import { listOf } from '../../grimoire/model';
import { sprite } from '../art';
import { el } from '../dom';
import { takesText } from '../facts';
import { holdsText, labelText, owedTexts, usedText } from './holdings';
import { sealedText } from '../room/assessor';

/** `control` is the button that was tapped, so a refusal can shake it. */
export type Payload = Record<string, string | number>;
export type Send = (kind: string, payload: Payload, control: HTMLElement) => void;

/** One choice: what it says, and what it does. */
export type Spec = { label: string; command: { kind: string; payload: Payload } };

/** The choices for the beat at the counter, by its kind. A trade the shop cannot take now offers only letting it go; an
 * ask offers its picks, in order, as the API lists them, or letting it go when the seal leaves none; a declinable offer
 * adds turning it down last. */
export function choiceSpecs(visit: CounterView): Spec[] {
  const next = (label: string): Spec => ({ label, command: { kind: 'next', payload: {} } });
  if (visit.terms != null) {
    return visit.terms.map((t) => ({ label: t.name, command: { kind: 'terms', payload: { visit: visit.beat, term: t.term } } }));
  }
  if (visit.kind === 'trade') {
    const take: Spec = { label: 'Take the trade', command: { kind: 'trade', payload: { visit: visit.beat } } };
    return visit.trade?.takeable === true ? [take, next('Let them go')] : [next('Let them go')];
  }
  const decline: Spec[] = visit.declinable ? [{ label: 'Turn it down', command: { kind: 'decline', payload: { visit: visit.beat } } }] : [];
  if (visit.kind === 'ask') {
    const picks = (visit.picks ?? []).map((p) => ({ label: p.name, command: { kind: 'choose', payload: { visit: visit.beat, pick: p.pick } } }));
    return [...(picks.length > 0 ? picks : [next('Let them go')]), ...decline];
  }
  return [next(visit.kind === 'diagnosis' ? 'Not now' : 'Continue'), ...decline];
}

function drawChoice(doc: Document, spec: Spec, send: Send): HTMLButtonElement {
  const b = el(doc, 'button', 'obj choice', spec.label);
  b.type = 'button';
  b.addEventListener('click', () => send(spec.command.kind, spec.command.payload, b));
  return b;
}

/** A wait the scene at the counter offers: it opens a sheet showing what passes before anything is sent. */
export type Offer = { label: string; open: () => void };

function offerButton(doc: Document, offer: Offer, className: string): HTMLButtonElement {
  const b = el(doc, 'button', className, offer.label);
  b.type = 'button';
  b.addEventListener('click', () => offer.open());
  return b;
}

/** Sitting in the front room with nobody at the counter, for the hours the API offers (`idle`). The label names no
 * place, since the vignette may be at the window or the stove. When the hours are the slot's last, sitting them ends the
 * slot, so the choice opens what ending it lets go first (`sitOut`): "Sit out the morning". */
export function idleSpec(idle: IdleView, slotLabel: string, sitOut: () => void): Spec | Offer {
  const { hours } = idle;
  if (idle.ends_slot) return { label: `Sit out the ${slotLabel.toLowerCase()}`, open: sitOut };
  return { label: hours === 1 ? 'Sit an hour' : `Sit ${hours} hours`, command: { kind: 'wait', payload: { hours } } };
}

/** The choice buttons (a scene's offered wait first), and the shop's one plain line when something was refused. Empty
 * until the lines are read. With nobody at the counter, the only choice is `idle`, when the API offers it. */
export function drawChoices(doc: Document, visit: CounterView | null, ready: boolean, message: string | null, send: Send,
  offer: Offer | null = null, idle: Spec | Offer | null = null): HTMLElement {
  const box = el(doc, 'div', 'choices');
  if (message !== null) {
    const line = el(doc, 'p', 'shop-line', message);
    line.setAttribute('role', 'status');
    box.append(line);
  }
  if (ready && visit === null && idle !== null) box.append('open' in idle ? offerButton(doc, idle, 'obj choice') : drawChoice(doc, idle, send));
  if (!ready || visit === null) return box;
  if (visit.sealed_until !== null) box.append(el(doc, 'p', 'shop-line sealed', sealedText(visit.sealed_until)));
  if (offer !== null) box.append(offerButton(doc, offer, 'obj choice wait-offer'));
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

/** What a term brings in, as the API says: a rarity's items, a secret's grimoire page, or nothing. */
export function bringsBlock(doc: Document, term: TermView): HTMLElement[] {
  if (term.kind === 'rarity') return term.brings.map((h) => itemBlock(doc, h, null, h.name));
  if (term.kind === 'secret') return [el(doc, 'span', 'item', el(doc, 'span', 'what', `A page in the grimoire: ${term.page ?? ''}`))];
  return [el(doc, 'span', 'item', el(doc, 'span', 'what', 'Nothing comes in'))];
}

/** Ebba's list beside a scene that shows it, drawn as her notes draw it. */
function listCard(doc: Document, list: BlankListView): HTMLElement {
  return el(doc, 'div', 'case-slot list-card', sheet(doc, listOf(list)));
}

function termsCard(doc: Document, terms: TermView[]): HTMLElement {
  const card = el(doc, 'div', 'case-slot trade-card terms-card');
  const kinds = { rarity: 'Rarity', secret: 'Secret', nothing: 'Nothing' } as const;
  card.append(...terms.map((t) => pair(doc, kinds[t.kind], ...bringsBlock(doc, t))), el(doc, 'b', 'cost', 'Paid when the work is done'));
  return card;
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

/** The card on the counter top beside the buttons: a trade's terms, what each of a patron's terms brings in, or the
 * diagnosis's slot, which opens the case. */
export function drawWork(doc: Document, visit: CounterView | null, ready: boolean, openCase: (control: HTMLElement) => void): HTMLElement {
  if (visit === null || !ready) return el(doc, 'div', 'case-slot none');
  if (visit.terms != null) return termsCard(doc, visit.terms);
  if (visit.kind === 'trade' && visit.trade !== null) return tradeCard(doc, visit.trade);
  if (visit.blank_list !== null) return listCard(doc, visit.blank_list);
  if (visit.kind !== 'diagnosis') return el(doc, 'div', 'case-slot none');
  const slot = el(doc, 'button', 'case-slot diagnosis-slot', el(doc, 'b', '', 'The case'), el(doc, 'span', 'k', 'Open it'));
  slot.type = 'button';
  slot.dataset['case'] = visit.case ?? '';
  slot.addEventListener('click', () => openCase(slot));
  return slot;
}
