// How the rings hang on a wide wall: as many pegs to a beam and as large a ring as let every ring show without the wall
// scrolling. Tries the rings' scale from the icons' (--iu) down to 1 and, at each, the most pegs to a beam first; the first
// that fits stands. Where none fits (a large text size) the one that leaves the least to scroll stands, never one that
// scrolls sideways, and the wall scrolls down, its scrollbar shown. A phone's wall is one row that scrolls sideways, so it is left alone.
import { PREFS_EVENT } from '../shell/prefs';

const SLACK = 1;

/** How far the wall scrolls as hung now: across counts past any distance down, so a sideways scroll is never chosen. */
function overflow(wall: HTMLElement): number {
  const down = Math.max(0, wall.scrollHeight - wall.clientHeight - SLACK);
  const across = Math.max(0, wall.scrollWidth - wall.clientWidth - SLACK);
  return across > 0 ? 1e9 + across : down;
}

function hang(wall: HTMLElement, k: number, pegs: number): void {
  wall.style.setProperty('--rk', String(k));
  wall.style.setProperty('--pegs', String(pegs));
}

/** Sets `--rk` and `--pegs` on the wall in `layer`, if it has one and the layout is wide. */
export function fitPegs(layer: HTMLElement): void {
  const wall = layer.querySelector<HTMLElement>('.keepings.pegged');
  if (wall === null || layer.dataset['layout'] !== 'wide') return;
  const rings = wall.querySelectorAll(':scope > .keep').length;
  const iu = Number(getComputedStyle(layer).getPropertyValue('--iu')) || 1;
  if (rings === 0) return;
  let best = { k: 1, pegs: rings, left: Infinity };
  for (let k = iu; k >= 1; k--) {
    for (let pegs = rings; pegs >= 1; pegs--) {
      hang(wall, k, pegs);
      const left = overflow(wall);
      if (left === 0) return;
      if (left < best.left) best = { k, pegs, left };
    }
  }
  hang(wall, best.k, best.pegs);
}

/** Refits the wall whenever its room or its type can change: on a resize, a text size or font chosen, the fonts loading. */
export function watchPegs(layer: HTMLElement): () => void {
  const refit = (): void => fitPegs(layer);
  const doc = layer.ownerDocument;
  const observer = new ResizeObserver(refit);
  observer.observe(layer);
  doc.addEventListener(PREFS_EVENT, refit);
  void doc.fonts?.ready.then(refit);
  return () => {
    observer.disconnect();
    doc.removeEventListener(PREFS_EVENT, refit);
  };
}
