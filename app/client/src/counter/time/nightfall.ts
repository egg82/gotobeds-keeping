// Night over the counter when a command moves the save to a later day, and a lighter shift of the light when it only
// changes the slot. The dark is one layer over the counter's layer (not in it, so the redraw leaves it running) that
// fades in, holds while the counter redraws underneath, and fades out on the new morning (`opacity` only; it is removed when it ends, so a settled screen redraws nothing). A tap
// or a key anywhere goes straight to the end; motion off draws the end at once. Nothing here waits on the player.
import { el } from '../dom';
import type { Counter } from '../facts';
import { lengthOf, passageOf, TIMING } from '../room/hour';

/** How long the dark may overrun its own length before it is taken away anyway (a browser that never ran it). */
const SLACK_MS = 600;
const ANNOUNCED_MS = 4000;

/** Says `said` once to a screen reader, in a status region that exists only for that. */
function announce(doc: Document, said: string): void {
  const note = el(doc, 'p', 'veil-said');
  note.setAttribute('role', 'status');
  doc.body.append(note);
  setTimeout(() => { note.textContent = said; }, 50);
  setTimeout(() => note.remove(), ANNOUNCED_MS);
}

/** Plays the passage from `before` (null when none is drawn) to `after` over `layer`; `land` draws what the command
 * brought (it replaces the layer's children). With nothing to play, or motion off, `land` runs at once. A night is
 * announced to a screen reader. */
export function nightfall(layer: HTMLElement, before: Counter | null, after: Counter, land: () => void): void {
  const doc = layer.ownerDocument;
  const passage = passageOf(before, after);
  if (passage.kind === 'night') announce(doc, `${after.slot.label}, ${after.day.weekday}, ${after.day.date}.`);
  if (passage.kind === 'none' || doc.documentElement.dataset['motion'] === 'off') {
    land();
    return;
  }
  const t = TIMING[passage.kind];
  const host = layer.parentElement ?? layer;
  const veil = el(doc, 'div', 'veil');
  veil.dataset['kind'] = passage.kind;
  veil.style.setProperty('--peak', String(passage.depth));
  veil.style.setProperty('--fall', `${t.fall}s`);
  veil.style.setProperty('--hold-until', `${t.fall + t.hold}s`);
  veil.style.setProperty('--rise', `${t.rise}s`);
  veil.setAttribute('aria-hidden', 'true');
  let landed = false;
  let over = false;
  const draw = (): void => {
    if (landed) return;
    landed = true;
    land();
  };
  const end = (): void => {
    if (over) return;
    over = true;
    draw();
    veil.remove();
    doc.removeEventListener('click', skip, true);
    doc.removeEventListener('keydown', skip, true);
  };
  function skip(e: Event): void {
    if (!layer.isConnected) return end();
    e.stopPropagation();
    e.preventDefault();
    end();
  }
  veil.addEventListener('animationend', (e) => {
    if (e.animationName === 'veil-in') draw();
    else end();
  });
  doc.addEventListener('click', skip, true);
  doc.addEventListener('keydown', skip, true);
  setTimeout(end, lengthOf(passage.kind) * 1000 + SLACK_MS);
  host.append(veil);
}
