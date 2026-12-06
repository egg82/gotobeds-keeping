// The back-room wall: every keeping in place hangs on its peg as a ring (docs/decisions/presentation.md, "Real art
// only"), tight until its due day and slack from it, so upkeep reads off the wall; a slack ring's frame offers its
// renewal with the price, opened on the ring's own screen, with no threading. The ring sprites are the cut set's `rings` kind; a face is drawn
// inside only when the person has a portrait, and the page never draws one itself.
import { sprite } from '../counter/art';
import { el } from '../counter/dom';
import { partsSay, priceEl } from '../counter/figure';
import { actionButton, decision, region } from '../actions/vocabulary';
import { renewWhy, type RenewFacts, type RingFacts } from './facts';

/** Opens a slack ring's screen, where it is renewed. */
export type OnRenew = (renew: RenewFacts, control: HTMLElement) => void;

export function face(doc: Document, ring: RingFacts): HTMLElement[] {
  if (ring.face === null) return [];
  const portrait = sprite(doc, 'faces', ring.face, 'face', 'max(1, round(down, calc(var(--iu) / 2), 1))');
  return [el(doc, 'span', 'med', sprite(doc, 'rings', 'disc', '', 'var(--iu)'), portrait)];
}

/** The frame's "Renew" with what it costs; it opens the ring's screen while the rules allow, and pulses refused otherwise. */
function renewButton(doc: Document, renew: RenewFacts, onRenew: OnRenew): HTMLElement[] {
  const button = actionButton(doc, 'renew', { ring: renew.ring }, 'obj renew', renew.workable ? (b) => onRenew(renew, b) : null, priceEl(doc, renew.price));
  button.setAttribute('aria-label', `Renew ${renew.title}: ${partsSay(renew.price)}. ${renew.due}.`);
  const why = renew.workable ? null : renewWhy(renew.refused);
  return why === null ? [button] : [button, el(doc, 'span', 'why', why)];
}

function hung(doc: Document, ring: RingFacts, onRenew: OnRenew): HTMLElement {
  const art = sprite(doc, 'rings', ring.slack ? 'slack' : 'tight', 'ring-art', 'var(--iu)');
  const li = decision(el(doc, 'li', ring.slack ? 'keep slack' : 'keep', el(doc, 'span', 'hang', art, ...face(doc, ring)),
    el(doc, 'b', 'kl', ring.name), el(doc, 'span', 'ks', ring.state),
    ...(ring.renew === null ? [] : renewButton(doc, ring.renew, onRenew))));
  li.dataset['ring'] = ring.ring;
  li.setAttribute('aria-label', `${ring.name}, for ${ring.who}: ${ring.state}`);
  return li;
}

/** One ring on its peg, read-only: the wall's own drawing with no rail and no renewal, for a screen that shows a ring as
 * evidence. */
export function drawRing(doc: Document, ring: RingFacts): HTMLElement {
  const peg = el(doc, 'ul', 'keepings', hung(doc, ring, () => undefined));
  peg.setAttribute('aria-label', ring.name);
  return peg;
}

export function drawWall(doc: Document, rings: RingFacts[], onRenew: OnRenew): HTMLElement {
  const wall = region(el(doc, 'ul', 'keepings', el(doc, 'li', 'rail')), 'wall');
  wall.setAttribute('aria-label', 'Keepings');
  wall.firstElementChild?.setAttribute('aria-hidden', 'true');
  if (rings.length === 0) wall.append(el(doc, 'li', 'bare', 'Nothing hangs here yet.'));
  for (const ring of rings) wall.append(hung(doc, ring, onRenew));
  return wall;
}
