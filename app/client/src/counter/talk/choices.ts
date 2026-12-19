// What the player may do about the beat at the counter, once its lines are read, by the beat's kind (a field): take or
// let go a trade, open a diagnosis's case first and then keep it for later, take one of an ask's picks, let a scene's
// visitor go without what they are owed or say it is not ready, or, once night work is promised, ask one of the patron's
// terms for it. A visitor with a remedy set aside for them takes it as the scene ends on "Go on": there is no hand-over. An offer the API marks `declinable` can also be turned down. A trade shows its hours before the button that spends them,
// and its take is offered only when the API says the trade is `takeable` now. A refusal that does come back shakes the
// control and says nothing.
import type { BlankListView, CounterView, HoldingView, TermView } from '../../api';
import { sheet } from '../../grimoire/draw';
import { listOf } from '../../grimoire/model';
import { sprite } from '../art';
import { el } from '../dom';
import { costFigures, refusedName, takesFigure, type SlotFacts } from '../facts';
import { ebbaNoteText, holdsFigure, labelText, NO_MORE_TEXT, owedFigures, usedText } from './holdings';
import { amount, costEls, figure, figureEl, plural } from '../figure';
import { sealedText } from '../room/assessor';
import { actionButton, labelOf, region, type ActionId, type Fill } from '../../actions/vocabulary';

/** `control` is the button that was tapped, so a refusal can shake it. `after` is the command count a sheet was drawn
 * for: the server refuses the command if the log has moved past it (the default is the counter's own count). */
export type Payload = Record<string, string | number>;
export type Send = (kind: string, payload: Payload, control: HTMLElement, after?: number) => void;

/** One choice: its action (what it says, from the vocabulary), and the command it sends. `quiet` marks a way of letting go,
 * drawn beneath the choices that take the work up; `primary` the choice that does, drawn across the row, and `lit` while
 * it is the only live action. */
export type Spec = { action: ActionId; fill: Fill; label: string; command: { kind: string; payload: Payload }; quiet?: true; primary?: true; lit?: true };

function spec(action: ActionId, fill: Fill, kind: string, payload: Payload = {}): Spec {
  return { action, fill, label: labelOf(action, fill), command: { kind, payload } };
}

/** The choices for the beat at the counter, by its kind, apart from a diagnosis's first, opening its case (`lookSpec`). A
 * trade the shop cannot take now offers only letting it go; an ask offers its picks, in order, as the API lists them, or
 * letting it go when the seal leaves none; a diagnosis the API says is `deferrable` offers keeping it for later, and any
 * other but the guided First letting the visitor go (an ordinary customer, whom nothing keeps); a declinable offer adds
 * turning it down last. */
export function choiceSpecs(visit: CounterView): Spec[] {
  const letGo = spec('let_go', { who: calledName(visit) }, 'next');
  if (visit.kind === 'scene') return sceneSpecs(visit, letGo);
  if (visit.terms != null) return visit.terms.map((t) => spec('ask_term', { name: t.name, visit: visit.beat }, 'terms', { visit: visit.beat, term: t.term }));
  if (visit.kind === 'trade') {
    const take = spec('take_trade', {}, 'trade', { visit: visit.beat });
    if (visit.trade?.settles === true) return [];
    return visit.trade?.takeable === true ? [take, letGo] : [letGo];
  }
  const decline: Spec[] = visit.declinable ? [{ ...spec('turn_down', { visit: visit.beat }, 'decline', { visit: visit.beat }), quiet: true }] : [];
  if (visit.kind === 'ask') {
    const picks = (visit.picks ?? []).filter((p) => p.daylight === null)
      .map((p) => spec('pick', { name: p.name }, 'choose', { visit: visit.beat, pick: p.pick }));
    const quiet = (visit.picks ?? []).some((p) => p.daylight !== null) ? { quiet: true as const } : {};
    // One pick on an ask that is no offer (Abner's, to carry a jar out): letting the visitor go is the other answer.
    const lone = picks.length === 1 && !visit.declinable ? [{ ...letGo, quiet: true as const }] : [];
    return [...(picks.length > 0 ? [...picks, ...lone] : [{ ...letGo, ...quiet }]), ...decline];
  }
  if (visit.kind === 'diagnosis') {
    const later = visit.deferrable ? [{ ...spec('keep_for_later', {}, 'next'), quiet: true as const }]
      : visit.guided === true ? [] : [{ ...letGo, quiet: true as const }];
    return [...later, ...decline];
  }
  return decline;
}

/** Why a guided First's visit holds the day while it is at the counter: the API refuses ending or waiting then
 * (`guided_open`), so End is inert and a tap on it says this. */
export function heldText(visit: CounterView): string {
  return `${calledName(visit)} is still waiting at the counter.`;
}

/** Why the Back room's door is greyed outside the night slot: a tap on it says this, and its name ends with it. */
export function backRoomByDayText(): string {
  return 'The back room is for the night, when there is work waiting.';
}

/** Why the Supplies basket is dimmed outside the afternoon, when nothing else brings stock in: a tap on it says this. */
export function suppliesByDayText(): string {
  return 'Supplies are brought in the afternoon.';
}

/** What the visitor is called, for a label that names them ("Let Wilf go"); "them" when the beat names nobody. */
function calledName(visit: CounterView): string {
  return visit.who[0]?.called ?? 'them';
}

/** A scene's choices: what it owes (`owingSpecs`), else, while the visitor can still be asked for something (`ask_open`),
 * letting them go, since the stop then holds a decision and no "Go on" shows. */
function sceneSpecs(visit: CounterView, letGo: Spec): Spec[] {
  const owing = owingSpecs(visit);
  return owing.length === 0 && visit.ask_open ? [letGo] : owing;
}

/** A scene's decision, when its visitor is owed something with nothing set aside for them: letting them go without it
 * while the shelf holds one (the wall note sets it aside) or when this is the day their promise falls due (`last_chance`:
 * the same words and the same lapse), or, when none is made and the promise has days left, saying it is not ready. A scene with nothing owed,
 * or with the remedy set aside (they take it as the scene ends), has no decision: it ends on the slip's "Go on"
 * (`goOnSpec`). */
function owingSpecs(visit: CounterView): Spec[] {
  const { owing } = visit;
  if (owing == null || owing.set_aside) return [];
  if (owing.asidable || owing.last_chance) return [{ ...spec('let_go_without', { who: calledName(visit) }, 'next'), quiet: true }];
  return [spec('not_ready', { remedy: owing.remedy.name }, 'next')];
}

/** Advancing a beat that holds no decision (a scene, or a trade that settles as the visitor goes): the slip's "Go on" at its
 * last line sends `next`. Null for any beat with a decision. */
export function goOnSpec(visit: CounterView | null): Spec | null {
  const plain = visit !== null && (visit.kind === 'scene' || visit.trade?.settles === true);
  return plain && choiceSpecs(visit).length === 0 ? spec('go_on', {}, 'next') : null;
}

/** A diagnosis's first choice: open its case, the primary action (lit while the visit is the guided First); for an ask
 * whose pick performs a daylight form (an everyday bottle, a knot or a smoke), that pick, which opens the form over the counter
 * (`openCase` opens any of them). */
export function lookOffer(visit: CounterView, openCase: (control: HTMLElement) => void): Offer | null {
  const form = visit.kind === 'ask' && visit.terms == null ? (visit.picks ?? []).find((p) => p.daylight !== null) : undefined;
  if (form !== undefined) return offer('pick', { name: form.name }, openCase);
  return visit.kind === 'diagnosis' && visit.terms == null
    ? { ...offer('look_into_it', {}, openCase), ...(visit.guided === true ? { lit: true as const } : {}) } : null;
}

function drawChoice(doc: Document, s: Spec, send: Send): HTMLButtonElement {
  const className = ['obj choice', ...(s.quiet === true ? ['quiet'] : []), ...(s.primary === true ? ['primary'] : []),
    ...(s.lit === true ? ['target'] : [])].join(' ');
  return actionButton(doc, s.action, s.fill, className, (b) => send(s.command.kind, s.command.payload, b));
}

/** A choice that opens a sheet or the case before anything is sent: a wait, looking into it. */
export type Offer = { action: ActionId; fill: Fill; label: string; open: (control: HTMLElement) => void; lit?: true };

export function offer(action: ActionId, fill: Fill, open: (control: HTMLElement) => void): Offer {
  return { action, fill, label: labelOf(action, fill), open };
}

function offerButton(doc: Document, o: Offer, className: string): HTMLButtonElement {
  return actionButton(doc, o.action, o.fill, o.lit === true ? `${className} target` : className, (b) => o.open(b));
}

/** Looking into a case whose serve the API says the hours refuse (`serve_refused`): stood down as End is (#413), greyed,
 * its name saying why in the figure's terms, and a tap that only moves the focus to letting the visitor go, which stays. */
function stoodDownLook(doc: Document, o: Offer, visit: CounterView, slot: string): HTMLButtonElement {
  const toLetGo = (b: HTMLElement): void => b.closest('.choices')?.querySelector<HTMLElement>('[data-action="let_go"]')?.focus();
  const button = actionButton(doc, o.action, o.fill, 'obj choice primary greyed', toLetGo);
  button.dataset['stoodDown'] = '';
  button.setAttribute('aria-disabled', 'true');
  button.setAttribute('aria-label', refusedName(o.label, visit.serve_hours, visit.serve_refused ?? 'not_enough_hours', slot));
  return button;
}

/** The choice buttons, and the shop's one plain line when something was refused. Empty until the lines are read, then a
 * diagnosis's opening its case first. With nobody at the counter, the only choice is the wait the API offers (`wait`),
 * quiet, since passing time is never the thing to do first. */
export function drawChoices(doc: Document, visit: CounterView | null, ready: boolean, message: string | null, send: Send, slot: string,
  wait: Offer | null = null, openCase: (control: HTMLElement) => void = () => undefined): HTMLElement {
  const box = region(el(doc, 'div', 'choices'), 'choices');
  if (message !== null) {
    const line = el(doc, 'p', 'shop-line', message);
    line.setAttribute('role', 'status');
    box.append(line);
  }
  if (ready && visit === null && wait !== null) box.append(offerButton(doc, wait, 'obj choice quiet wait-offer'));
  if (!ready || visit === null) return box;
  if (visit.sealed_until !== null) box.append(el(doc, 'p', 'shop-line sealed', sealedText(visit.sealed_until)));
  if (visit.night_short !== null) box.append(el(doc, 'p', 'shop-line sealed', nightShortText(visit.night_short)));
  const look = lookOffer(visit, openCase);
  if (look !== null) box.append(visit.serve_refused !== null ? stoodDownLook(doc, look, visit, slot) : offerButton(doc, look, 'obj choice primary'));
  box.append(...choiceSpecs(visit).map((spec) => drawChoice(doc, spec, send)));
  if (visit.terms != null) box.append(termsCard(doc, visit.terms));
  const promise = promiseCard(doc, visit);
  if (promise !== null) box.append(promise);
  return box;
}

/** A pick that promises the drink from Lettice's second cup (its `blanks`): the memories it costs, every jar label, and
 * that they are paid at the ending, not now. Drawn under the picks, as the terms card is. */
export function promiseCard(doc: Document, visit: CounterView): HTMLElement | null {
  const n = (visit.picks ?? []).find((p) => p.blanks !== null)?.blanks;
  if (n === undefined || n === null) return null;
  const cost = figure(amount(n, 'memories', '−'), `Costs ${plural(n, 'memory', 'memories')}: you'd forget Ebba, and every jar label goes blank`);
  return el(doc, 'div', 'trade-card terms-card promise-card', pair(doc, 'The drink', figureEl(doc, cost)),
    el(doc, 'b', 'cost', 'Paid at the ending'));
}

/** What a visit at the counter says when tonight is too short for its night work, with the hours the server sent. */
export function nightShortText(short: { need: number; left: number }): string {
  return `This working needs ${short.need} hours. Only ${short.left} are left before it falls due.`;
}

export function pair(doc: Document, key: string, ...value: Node[]): HTMLElement {
  return el(doc, 'div', 'pair', el(doc, 'span', 'k', key), el(doc, 'span', 'v', ...value));
}

/** One thing a command moves: its name and icon, what the shop holds of it now and after, what it is for, and owed warnings. */
export function itemBlock(doc: Document, holding: HoldingView | undefined, icon: Node | null, name: string): HTMLElement {
  const block = el(doc, 'span', 'item');
  block.append(el(doc, 'span', 'what', ...(icon === null ? [] : [icon]), name));
  if (holding === undefined) return block;
  block.append(figureEl(doc, holdsFigure(holding), 'hold'));
  const used = usedText(holding);
  if (used !== null) block.append(el(doc, 'span', 'used', used));
  const label = labelText(holding);
  if (label !== null) block.append(el(doc, 'span', 'used', label));
  if (holding.no_more) block.append(el(doc, 'span', 'used', NO_MORE_TEXT), ...holding.ebba_notes.map((n) => el(doc, 'span', 'used', ebbaNoteText(n))));
  block.append(...owedFigures(holding).map((o) => el(doc, 'span', 'owed', o.who, ' ', figureEl(doc, o.figure))));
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

/** The one card every price choice is read from: a row per term in the choices' order, each headed with its choice's own
 * words, so a row and its choice match at a glance. Drawn directly under those choices on the wall and on a phone; on a
 * wide screen the counter top draws it (`drawWork`). It is not a `case-slot` here: the room's refresh swaps the first of
 * those for the counter top's card. */
export function termsCard(doc: Document, terms: TermView[]): HTMLElement {
  const card = el(doc, 'div', 'trade-card terms-card');
  card.append(...terms.map((t) => el(doc, 'div', 'pair term', el(doc, 'span', 'k', t.name), el(doc, 'span', 'v', ...bringsBlock(doc, t)))),
    el(doc, 'b', 'cost', 'Paid when the work is done'));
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
    ...(trade.settles ? [] : [figureEl(doc, takesFigure(trade.hours), 'cost')]),
  );
  return card;
}

/** A diagnosis whose serve takes hours: whose serve it is and what it takes ("Serving Ivy · Takes 1 h", the name from
 * the visit's `who`), and, when the slot has fewer, what is left ("0 h left"). Its accessible name is whose it is. */
function costCard(doc: Document, visit: CounterView, slot: SlotFacts | null): HTMLElement {
  const whose = `Serving ${calledName(visit)}`;
  const [takes, ...left] = costEls(doc, costFigures(visit.serve_hours, visit.serve_refused, slot));
  const row = el(doc, 'span', 'cost-row', el(doc, 'span', 'k whose', whose), ' · ', ...(takes === undefined ? [] : [takes]));
  const card = el(doc, 'div', 'case-slot trade-card cost-card', row, ...left);
  card.setAttribute('role', 'group');
  card.setAttribute('aria-label', whose);
  return card;
}

/** The card on the counter top beside the buttons: a patron's price (shown on a wide screen only; a phone shows it under
 * its choices), a trade's terms, Ebba's list, or what serving an ordinary customer takes. Any other diagnosis has none:
 * its case opens from the choices row's "Look into it", the one control that does. */
export function drawWork(doc: Document, visit: CounterView | null, ready: boolean, slot: SlotFacts | null = null): HTMLElement {
  if (visit === null || !ready) return el(doc, 'div', 'case-slot none');
  if (visit.terms != null) {
    const card = termsCard(doc, visit.terms);
    card.classList.add('case-slot');
    return card;
  }
  if (visit.kind === 'diagnosis' && visit.serve_hours > 0) return costCard(doc, visit, slot);
  if (visit.kind === 'trade' && visit.trade !== null) return tradeCard(doc, visit.trade);
  if (visit.blank_list !== null) return listCard(doc, visit.blank_list);
  return el(doc, 'div', 'case-slot none');
}
