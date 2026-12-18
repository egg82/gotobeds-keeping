// The back-room wall: every keeping in place hangs on its peg as a ring (docs/decisions/presentation.md, "Real art
// only"), tight until its due day and slack from it, so upkeep reads off the wall; a slack ring's frame offers its
// renewal with the price, opened on the ring's own screen, with no threading. The ring sprites are the cut set's `rings` kind; a face is drawn
// inside only when the person has a portrait, and the page never draws one itself.
import { sprite } from '../counter/art';
import { el } from '../counter/dom';
import { partsSay, partsText, priceEl } from '../counter/figure';
import { actionButton, decision, region } from '../actions/vocabulary';
import type { RenewFacts, RingFacts } from './facts';
import { renewWhy } from './why';

/** Opens a slack ring's screen, where it is renewed. */
export type OnRenew = (renew: RenewFacts, control: HTMLElement) => void;
/** Chooses the night slip of a ring the night's work lists, or none. */
export type OnSlip = (ring: string | null) => void;

export function face(doc: Document, ring: RingFacts): HTMLElement[] {
  if (ring.face === null) return [];
  const portrait = sprite(doc, 'faces', ring.face, 'face', 'max(1, round(down, calc(var(--rk) / 2), 1))');
  return [el(doc, 'span', 'med', sprite(doc, 'rings', 'disc', '', 'var(--rk)'), portrait)];
}

/** The frame's "Renew" with what it costs; it opens the ring's screen while the rules allow, and pulses refused otherwise. */
function renewButton(doc: Document, ring: RingFacts, renew: RenewFacts, onRenew: OnRenew): HTMLElement[] {
  const button = actionButton(doc, 'renew', { ring: renew.ring, name: ring.name }, 'obj renew', renew.workable ? (b) => onRenew(renew, b) : null, priceEl(doc, renew.price));
  button.setAttribute('aria-label', `Renew: ${ring.name}. ${partsText(renew.price)}. ${partsSay(renew.price)}. ${renew.due}.`);
  const why = renew.workable ? null : renewWhy(renew.refused);
  return why === null ? [button] : [button, el(doc, 'span', 'why', why)];
}

/** The beam's length over one ring, with the iron hook it hangs from (the room's art, at the room's scale). */
function peg(doc: Document): HTMLElement {
  const beam = el(doc, 'span', 'peg', sprite(doc, 'room', 'hook', 'hook', 'var(--ru)'));
  beam.setAttribute('aria-hidden', 'true');
  return beam;
}

/** A ring's frame; with `pick` a slack ring's art and words are a button that chooses it: for the wall's one Renew, or its
 * night slip when the night's work lists it. */
function hung(doc: Document, ring: RingFacts, pick: ((li: HTMLElement) => void) | null = null, pegged = true): HTMLElement {
  const art = sprite(doc, 'rings', ring.slack ? 'slack' : 'tight', 'ring-art', 'var(--rk)');
  const body = [el(doc, 'span', 'hang', art, ...face(doc, ring)), el(doc, 'b', 'kl', ring.name), el(doc, 'span', 'ks', ring.state)];
  const li = el(doc, 'li', ring.slack ? 'keep slack' : 'keep', ...(pegged ? [peg(doc)] : []));
  if (pick === null || ring.renew === null) li.append(...body);
  else {
    const choose = el(doc, 'button', 'pick', ...body);
    choose.type = 'button';
    choose.dataset['control'] = 'ring';
    choose.addEventListener('click', () => pick(li));
    li.append(choose);
  }
  li.dataset['ring'] = ring.ring;
  li.setAttribute('aria-label', `${ring.name}, for ${ring.who}: ${ring.state}`);
  return li;
}

/** One ring, read-only: the wall's own drawing with no beam and no renewal, for a screen that shows a ring as
 * evidence. */
export function drawRing(doc: Document, ring: RingFacts): HTMLElement {
  const one = el(doc, 'ul', 'keepings', hung(doc, ring, null, false));
  one.setAttribute('aria-label', ring.name);
  return one;
}

/** The wall: the rings on the beam, and under them the one Renew for the chosen slack ring (the first until another is
 * tapped), so the cost is said once however many rings are slack. A ring the night's work lists is renewed from its night
 * slip, so the bar offers it no Renew (docs/decisions/principles.md, "One action, one word, one place"), and tapping it
 * chooses that slip. */
export function drawWall(doc: Document, rings: RingFacts[], onRenew: OnRenew, onSlip: OnSlip = () => {}): HTMLElement {
  const beam = el(doc, 'ul', 'keepings pegged');
  beam.setAttribute('aria-label', 'Keepings');
  if (rings.length === 0) beam.append(el(doc, 'li', 'bare', 'Nothing hangs here yet.'));
  const bar = el(doc, 'div', 'renew-bar');
  const frames = new Map<string, HTMLElement>();
  const choose = (ring: RingFacts): void => {
    for (const [id, li] of frames) {
      li.classList.toggle('chosen', id === ring.ring);
      li.querySelector('.pick')?.setAttribute('aria-pressed', String(id === ring.ring));
    }
    frames.get(ring.ring)?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
    const night = ring.renew?.night === true;
    bar.replaceChildren(...(ring.renew === null || night ? [] : renewButton(doc, ring, ring.renew, onRenew)));
    onSlip(night ? ring.ring : null);
  };
  const slack = rings.filter((r) => r.renew !== null);
  for (const ring of rings) {
    const li = hung(doc, ring, () => choose(ring));
    frames.set(ring.ring, li);
    beam.append(li);
  }
  const first = slack.find((r) => r.renew?.night === false);
  if (first !== undefined) choose(first);
  return decision(region(el(doc, 'div', 'wall-hang', beam, bar), 'wall'));
}
