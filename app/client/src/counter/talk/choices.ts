// What the player may do about the beat at the counter, once its lines are read, by the beat's kind (a field): take or
// let go a trade, open a diagnosis's case first and then keep it for later, take one of an ask's picks, hand over what a
// scene's visitor is owed or say it is not ready, or, once night work is promised, ask one of the patron's terms for it. An offer the API marks `declinable` can also be turned down. A trade shows its hours before the button that spends them,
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

/** One choice: what it says, and what it does. `quiet` marks a way of letting go, drawn beneath the choices that take the
 * work up; `primary` the choice that does, drawn across the row, and `lit` while it is the only live action. */
export type Spec = { label: string; command: { kind: string; payload: Payload }; quiet?: true; primary?: true; lit?: true };

/** The choices for the beat at the counter, by its kind, apart from a diagnosis's first, opening its case (`lookSpec`). A
 * trade the shop cannot take now offers only letting it go; an ask offers its picks, in order, as the API lists them, or
 * letting it go when the seal leaves none; a diagnosis the API says is `deferrable` offers keeping it for later; a
 * declinable offer adds turning it down last. */
export function choiceSpecs(visit: CounterView, waiting = false): Spec[] {
  const next = (label: string): Spec => ({ label, command: { kind: 'next', payload: {} } });
  if (visit.kind === 'scene') return owingSpecs(visit, waiting);
  if (visit.terms != null) {
    return visit.terms.map((t) => ({ label: t.name, command: { kind: 'terms', payload: { visit: visit.beat, term: t.term } } }));
  }
  if (visit.kind === 'trade') {
    const take: Spec = { label: 'Take the trade', command: { kind: 'trade', payload: { visit: visit.beat } } };
    return visit.trade?.takeable === true ? [take, next('Let them go')] : [next('Let them go')];
  }
  const decline: Spec[] = visit.declinable
    ? [{ label: 'Turn it down', command: { kind: 'decline', payload: { visit: visit.beat } }, quiet: true }] : [];
  if (visit.kind === 'ask') {
    const picks = (visit.picks ?? []).map((p) => ({ label: p.name, command: { kind: 'choose', payload: { visit: visit.beat, pick: p.pick } } }));
    return [...(picks.length > 0 ? picks : [next('Let them go')]), ...decline];
  }
  if (visit.kind === 'diagnosis') return [...(visit.deferrable ? [{ ...next('Keep it for later'), quiet: true as const }] : []), ...decline];
  return decline;
}

const lower = (name: string): string => name.charAt(0).toLowerCase() + name.slice(1);

/** A scene's decisions, when its visitor is owed something: handing it over when the API says it can be, then letting them
 * go without it (not offered on the guided First); or, when it is not made, saying so. A scene that offers a wait (the
 * wait is drawn first, `waiting`) lets them go beside it. A scene with nothing owed and no wait has no decision: it ends
 * on the slip's "Go on" (`goOnSpec`). */
function owingSpecs(visit: CounterView, waiting: boolean): Spec[] {
  const { owing } = visit;
  const first = visit.who[0]?.name.split(' ')[0] ?? 'them';
  if (owing == null) return waiting ? [{ label: `Let ${first} go`, command: { kind: 'next', payload: {} }, quiet: true }] : [];
  const name = lower(owing.remedy.name);
  if (!owing.handable) return [{ label: `Say the ${name} is not ready`, command: { kind: 'next', payload: {} } }];
  const hand: Spec = { label: `Hand over the ${name}`, command: { kind: 'hand_over', payload: { visit: owing.visit } }, primary: true,
    ...(owing.leavable ? {} : { lit: true as const }) };
  return owing.leavable ? [hand, { label: `Let ${first} go without it`, command: { kind: 'next', payload: {} }, quiet: true }] : [hand];
}

/** Advancing a scene that holds no decision: the slip's "Go on" at its last line sends `next`. Null for any beat with a decision. */
export function goOnSpec(visit: CounterView | null, waiting = false): Spec | null {
  return visit !== null && visit.kind === 'scene' && choiceSpecs(visit, waiting).length === 0 ? { label: 'Go on', command: { kind: 'next', payload: {} } } : null;
}

/** A diagnosis's first choice: open its case, the primary action (lit while the visit is the guided First). */
export function lookOffer(visit: CounterView, openCase: (control: HTMLElement) => void): Offer | null {
  return visit.kind === 'diagnosis' && visit.terms == null
    ? { label: 'Look into it', open: openCase, ...(visit.guided === true ? { lit: true as const } : {}) } : null;
}

function drawChoice(doc: Document, spec: Spec, send: Send): HTMLButtonElement {
  const b = el(doc, 'button', ['obj choice', ...(spec.quiet === true ? ['quiet'] : []), ...(spec.primary === true ? ['primary'] : []),
    ...(spec.lit === true ? ['target'] : [])].join(' '), spec.label);
  b.type = 'button';
  b.addEventListener('click', () => send(spec.command.kind, spec.command.payload, b));
  return b;
}

/** A wait the scene at the counter offers: it opens a sheet showing what passes before anything is sent. */
export type Offer = { label: string; open: (control: HTMLElement) => void; lit?: true };

function offerButton(doc: Document, offer: Offer, className: string): HTMLButtonElement {
  const b = el(doc, 'button', offer.lit === true ? `${className} target` : className, offer.label);
  b.type = 'button';
  b.addEventListener('click', () => offer.open(b));
  return b;
}

/** What a wait does, by the place of the vignette it will draw (`idle.place`): an hour spent there. */
const SIT_AT: Record<IdleView['place'], string> = {
  window: 'Watch the street', stove: 'Sit by the stove', door: 'Stand in the doorway', shop: 'Mind the shop',
};

/** Sitting in the front room with nobody at the counter, for the hours the API offers (`idle`), labelled with what you do
 * and where, keyed on the place the API names: "Sit by the stove an hour". When the hours are the slot's last, sitting
 * them ends the slot, so the choice opens what ending it lets go first (`sitOut`): "Sit out the morning". */
export function idleSpec(idle: IdleView, slotLabel: string, sitOut: () => void): Spec | Offer {
  const { hours } = idle;
  if (idle.ends_slot) return { label: `Sit out the ${slotLabel.toLowerCase()}`, open: sitOut };
  const at = SIT_AT[idle.place];
  return { label: hours === 1 ? `${at} for an hour` : `${at} for ${hours} hours`, command: { kind: 'wait', payload: { hours } } };
}

/** The choice buttons (a scene's offered wait first), and the shop's one plain line when something was refused. Empty
 * until the lines are read, then a diagnosis's opening its case first. With nobody at the counter, the only choice is `idle`, when the API offers it. */
export function drawChoices(doc: Document, visit: CounterView | null, ready: boolean, message: string | null, send: Send,
  offer: Offer | null = null, idle: Spec | Offer | null = null, openCase: (control: HTMLElement) => void = () => undefined): HTMLElement {
  const box = el(doc, 'div', 'choices');
  if (message !== null) {
    const line = el(doc, 'p', 'shop-line', message);
    line.setAttribute('role', 'status');
    box.append(line);
  }
  if (ready && visit === null && idle !== null) box.append('open' in idle ? offerButton(doc, idle, 'obj choice') : drawChoice(doc, idle, send));
  if (!ready || visit === null) return box;
  if (visit.sealed_until !== null) box.append(el(doc, 'p', 'shop-line sealed', sealedText(visit.sealed_until)));
  if (offer !== null) box.append(offerButton(doc, offer, 'obj choice wait-offer primary'));
  const look = lookOffer(visit, openCase);
  if (look !== null) box.append(offerButton(doc, look, 'obj choice primary'));
  box.append(...choiceSpecs(visit, offer !== null).map((spec) => drawChoice(doc, spec, send)));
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
