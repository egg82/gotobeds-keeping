// What the player may do about the beat at the counter, once its lines are read, by the beat's kind (a field): take or
// let go a trade, put a diagnosis off, carry on from a scene. A trade shows its hours before the button that spends them,
// and the button is dead while the slot cannot pay them, so the rules' refusals are not reachable by a tap. A refusal that does come back shakes the control and says nothing.
import type { CounterView } from '../../api';
import { sprite } from '../art';
import { el, inert } from '../dom';
import type { Counter } from '../facts';

/** `control` is the button that was tapped, so a refusal can shake it. */
export type Send = (kind: string, payload: Record<string, string>, control: HTMLElement) => void;

/** True when the trade's hours can be paid from this slot. The server checks the same two rules. */
export function canTrade(counter: Counter, visit: CounterView): boolean {
  const trade = visit.trade;
  return trade !== null && !counter.slot.closed && counter.slot.hoursLeft >= trade.hours;
}

/** One choice: what it says, and what it does. A `dead` choice is drawn but answers a tap with a shake only. */
export type Spec = { label: string; dead: boolean; command: { kind: string; payload: Record<string, string> } };

/** The choices for the beat at the counter, by its kind. */
export function choiceSpecs(counter: Counter, visit: CounterView): Spec[] {
  const next = (label: string): Spec => ({ label, dead: false, command: { kind: 'next', payload: {} } });
  if (visit.kind === 'trade') {
    const take: Spec = { label: 'Take the trade', dead: !canTrade(counter, visit), command: { kind: 'trade', payload: { visit: visit.beat } } };
    return [take, next('Let them go')];
  }
  return [next(visit.kind === 'diagnosis' ? 'Not now' : 'Continue')];
}

function drawChoice(doc: Document, spec: Spec, send: Send): HTMLButtonElement {
  if (spec.dead) return inert(doc, 'obj choice', spec.label);
  const b = el(doc, 'button', 'obj choice', spec.label);
  b.type = 'button';
  b.addEventListener('click', () => send(spec.command.kind, spec.command.payload, b));
  return b;
}

/** The choice buttons, and the shop's one plain line when something was refused. Empty until the lines are read. */
export function drawChoices(doc: Document, counter: Counter, ready: boolean, message: string | null, send: Send): HTMLElement {
  const box = el(doc, 'div', 'choices');
  if (message !== null) {
    const line = el(doc, 'p', 'shop-line', message);
    line.setAttribute('role', 'status');
    box.append(line);
  }
  if (ready && counter.visit !== null) box.append(...choiceSpecs(counter, counter.visit).map((spec) => drawChoice(doc, spec, send)));
  return box;
}

function pair(doc: Document, key: string, ...value: Node[]): HTMLElement {
  return el(doc, 'div', 'pair', el(doc, 'span', 'k', key), el(doc, 'span', 'v', ...value));
}

function tradeCard(doc: Document, trade: NonNullable<CounterView['trade']>): HTMLElement {
  const card = el(doc, 'div', 'case-slot trade-card');
  const gives = trade.offers.map((o) => el(doc, 'span', 'item', o.icon === null ? '' : sprite(doc, 'icons', o.icon, 'icon grade', 'var(--su)'), o.name));
  const wants = trade.wants.map((w) => el(doc, 'span', 'item', w.name));
  card.append(
    pair(doc, 'Offers', ...gives), pair(doc, 'Wants', ...wants),
    el(doc, 'b', 'cost', `Takes ${trade.hours} ${trade.hours === 1 ? 'hour' : 'hours'}`),
  );
  return card;
}

/** The card on the counter top beside the buttons: a trade's terms, or the diagnosis's slot, which opens the case. */
export function drawWork(doc: Document, visit: CounterView | null, ready: boolean, openCase: (control: HTMLElement) => void): HTMLElement {
  if (visit === null || !ready) return el(doc, 'div', 'case-slot');
  if (visit.kind === 'trade' && visit.trade !== null) return tradeCard(doc, visit.trade);
  if (visit.kind !== 'diagnosis') return el(doc, 'div', 'case-slot');
  const slot = el(doc, 'button', 'case-slot diagnosis-slot', el(doc, 'b', '', 'The case'), el(doc, 'span', 'k', 'Open it'));
  slot.type = 'button';
  slot.dataset['case'] = visit.case ?? '';
  slot.addEventListener('click', () => openCase(slot));
  return slot;
}
