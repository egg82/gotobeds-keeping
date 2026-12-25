// The clock for motion that never ends (docs/decisions/presentation.md, "One start press, and motion that comes to
// rest"). A running animation has the browser compose the page at every refresh, 120 times a second on a fast screen,
// whatever its picture does. So the stylesheet pauses each endless animation, and this moves them all together, only
// when a picture changes: a sprite strip at its next frame (`--frames`, the frames in its loop), anything else
// SMOOTH_HZ times a second. An animation starting wakes it, so it stops with the last one: under a covering page, with
// motion off, or in a hidden tab, where no frame is given.

/** Often enough that a slow fade never shows its steps, and the window's rain falls at the same beat. */
const SMOOTH_HZ = 15;

const drawings = new WeakMap<Element, (now: number) => void>();

/** Draws `node`, a canvas, each time its own endless animation moves on. */
export function onBeat(node: Element, draw: (now: number) => void): void {
  drawings.set(node, draw);
}

/** Milliseconds between one picture of the animation and the next. */
function beatOf(target: Element, duration: number): number {
  const frames = parseInt(getComputedStyle(target).getPropertyValue('--frames'), 10);
  return frames > 0 ? duration / frames : 1000 / SMOOTH_HZ;
}

export function startIdleMotion(doc: Document): void {
  const shown = new WeakMap<Animation, number>();
  let waiting = false;

  const beat = (): void => {
    waiting = false;
    const now = performance.now();
    let next = Infinity;
    for (const animation of doc.getAnimations()) {
      const effect = animation.effect;
      if (animation.playState !== 'paused' || !(effect instanceof KeyframeEffect) || effect.target === null) continue;
      const { duration, iterations } = effect.getTiming();
      if (iterations !== Infinity || typeof duration !== 'number') continue;
      const every = beatOf(effect.target, duration);
      const count = Math.floor(now / every);
      if (shown.get(animation) !== count) {
        shown.set(animation, count);
        animation.currentTime = now;
        drawings.get(effect.target)?.(now);
      }
      next = Math.min(next, (count + 1) * every);
    }
    if (next < Infinity) wait(next - now);
  };
  const wait = (ms: number): void => {
    waiting = true;
    setTimeout(() => requestAnimationFrame(beat), Math.ceil(ms));
  };
  doc.addEventListener('animationstart', () => { if (!waiting) wait(0); });
}
