// Draws the window's falling snow or rain (room/falling.ts) on a canvas over the view, in the view's own backdrop
// pixels scaled by --vk. Presentation only: it stops when the window leaves the page and while motion is off.
import { PREFS_EVENT } from '../../shell/prefs';
import { layersOf, layerAt, type Look } from './falling';

const FRAME_MS = 66;

function drawFlecks(ctx: CanvasRenderingContext2D, look: Look, w: number, h: number, tick: number): void {
  ctx.clearRect(0, 0, w, h);
  ctx.globalAlpha = look.alpha;
  for (let layer = 0; layer < layersOf(look); layer++) {
    for (const f of layerAt(look, layer, w, h, tick)) {
      if (look.kind === 'snow') {
        ctx.fillRect(f.x, f.y, f.size, f.size);
        continue;
      }
      for (let k = 0; k < look.dy; k++) ctx.fillRect(f.x - Math.round((k * look.dx) / look.dy), f.y + k, 1, 1);
    }
  }
}

function fit(canvas: HTMLCanvasElement, view: HTMLElement): { w: number; h: number } {
  const vk = Math.max(1, parseInt(getComputedStyle(view).getPropertyValue('--vk'), 10) || 1);
  const w = Math.floor(view.clientWidth / vk);
  const h = Math.floor(view.clientHeight / vk);
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
    canvas.style.width = `${w * vk}px`;
    canvas.style.height = `${h * vk}px`;
  }
  return { w, h };
}

/** Starts the canvas falling once the window is on the page; it ends itself when the window is taken off. */
export function fall(canvas: HTMLCanvasElement, view: HTMLElement, look: Look): void {
  const doc = canvas.ownerDocument;
  if (typeof requestAnimationFrame !== 'function') return;
  const still = (): boolean => doc.documentElement.dataset['motion'] === 'off';
  let last = -FRAME_MS;
  let running = false;
  const frame = (now: number): void => {
    if (!canvas.isConnected) {
      doc.removeEventListener(PREFS_EVENT, wake);
      running = false;
      return;
    }
    if (still()) {
      running = false;
      canvas.getContext('2d')?.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }
    if (now - last >= FRAME_MS) {
      last = now;
      const ctx = canvas.getContext('2d');
      const { w, h } = fit(canvas, view);
      if (ctx !== null) {
        ctx.fillStyle = getComputedStyle(canvas).color;
        drawFlecks(ctx, look, w, h, now);
      }
    }
    requestAnimationFrame(frame);
  };
  const wake = (): void => {
    if (running || still() || !canvas.isConnected) return;
    running = true;
    requestAnimationFrame(frame);
  };
  doc.addEventListener(PREFS_EVENT, wake);
  running = true;
  requestAnimationFrame(frame);
}
