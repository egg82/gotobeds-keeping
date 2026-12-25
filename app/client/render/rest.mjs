// Motion that comes to rest (docs/decisions/presentation.md), over one drawn screen: an animation that never ends is
// paused, and the page's idle clock (src/shell/idle.ts) moves it only when its picture changes. One left running has the
// browser compose the page at every refresh. `endless` runs in the page and names each one running.
export function endless() {
  return document.getAnimations().filter((a) => a.playState === 'running' && a.effect.getComputedTiming().iterations === Infinity)
    .map((a) => a.animationName ?? a.transitionProperty ?? a.id).sort();
}

/** Endless animations still left running, by name; one no screen runs any more fails the run. */
export const HELD = ['breathe', 'coals', 'drift', 'dx-glow', 'fg-flame', 'flame', 'make-glow', 'th-glow'];
