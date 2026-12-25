// The clock for motion that never ends (docs/decisions/presentation.md, "One start press, and motion that comes to
// rest"). A running animation has the browser compose the page at every refresh, 120 times a second on a fast screen,
// whatever its picture does. So the stylesheet pauses each endless animation, and this moves them all together, only
// when a picture changes: SMOOTH_HZ times a second, or for a sprite strip (`--frames`, the frames in its loop) on the one
// of those beats nearest its next frame, so that a strip never costs the page a drawing of its own. An animation starting wakes it, so it stops with the last one: under a covering page, with
// motion off, or in a hidden tab, where no frame is given.

/** Often enough that a slow fade never shows its steps, and the window's rain falls at the same beat. */
const SMOOTH_HZ = 15;
const BEAT = 1000 / SMOOTH_HZ;

const drawings = new WeakMap<Element, (now: number) => void>();

/** Draws `node`, a canvas, each time its own endless animation moves on. */
export function onBeat(node: Element, draw: (now: number) => void): void {
  drawings.set(node, draw);
}

/** Milliseconds a frame of the target's strip is shown for; null when it is no strip. */
function stripOf(target: Element, duration: number): number | null {
  const frames = parseInt(getComputedStyle(target).getPropertyValue('--frames'), 10);
  return frames > 0 ? duration / frames : null;
}

export function startIdleMotion(doc: Document): void {
  const shown = new WeakMap<Animation, number>();
  let waiting = false;

  const beat = (): void => {
    waiting = false;
    const now = performance.now();
    const beats = Math.floor(now / BEAT);
    let next = Infinity;
    for (const animation of doc.getAnimations()) {
      const effect = animation.effect;
      if (animation.playState !== 'paused' || !(effect instanceof KeyframeEffect) || effect.target === null) continue;
      const { duration, iterations } = effect.getTiming();
      if (iterations !== Infinity || typeof duration !== 'number') continue;
      const strip = stripOf(effect.target, duration);
      const count = strip === null ? beats : Math.floor(((beats + 0.5) * BEAT) / strip);
      if (shown.get(animation) !== count) {
        shown.set(animation, count);
        animation.currentTime = strip === null ? now : (count + 0.5) * strip;
        drawings.get(effect.target)?.(now);
      }
      const due = strip === null ? beats + 1 : Math.ceil(((count + 1) * strip) / BEAT - 0.5);
      next = Math.min(next, Math.max(due, beats + 1) * BEAT);
    }
    if (next < Infinity) wait(next - now);
  };
  const wait = (ms: number): void => {
    waiting = true;
    setTimeout(() => requestAnimationFrame(beat), Math.ceil(ms));
  };
  doc.addEventListener('animationstart', () => { if (!waiting) wait(0); });
}
