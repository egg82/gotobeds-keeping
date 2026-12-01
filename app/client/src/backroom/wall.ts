// The back-room wall: every keeping in place hangs on its peg as a ring (docs/decisions.md, "Real art only"), tight
// until its due day and slack from it, so upkeep reads off the wall. The ring sprites are the cut set's `rings` kind;
// a face is drawn inside only when the person has a portrait, and the page never draws one itself.
import { sprite } from '../counter/art';
import { el } from '../counter/dom';
import type { RingFacts } from './facts';

function face(doc: Document, ring: RingFacts): HTMLElement[] {
  if (ring.face === null) return [];
  const portrait = sprite(doc, 'faces', ring.face, 'face', 'max(1, round(down, calc(var(--iu) / 2), 1))');
  return [el(doc, 'span', 'med', sprite(doc, 'rings', 'disc', '', 'var(--iu)'), portrait)];
}

function hung(doc: Document, ring: RingFacts): HTMLElement {
  const art = sprite(doc, 'rings', ring.slack ? 'slack' : 'tight', 'ring-art', 'var(--iu)');
  const li = el(doc, 'li', ring.slack ? 'keep slack' : 'keep', el(doc, 'span', 'hang', art, ...face(doc, ring)),
    el(doc, 'b', 'kl', ring.name), el(doc, 'span', 'ks', ring.state));
  li.dataset['ring'] = ring.ring;
  li.setAttribute('aria-label', `${ring.name}, for ${ring.who}: ${ring.state}`);
  return li;
}

export function drawWall(doc: Document, rings: RingFacts[]): HTMLElement {
  const wall = el(doc, 'ul', 'keepings', el(doc, 'li', 'rail'));
  wall.setAttribute('aria-label', 'Keepings');
  wall.firstElementChild?.setAttribute('aria-hidden', 'true');
  if (rings.length === 0) wall.append(el(doc, 'li', 'bare', 'Nothing hangs here yet.'));
  for (const ring of rings) wall.append(hung(doc, ring));
  return wall;
}
