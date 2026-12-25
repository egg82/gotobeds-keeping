// Draws the window's falling snow or rain (room/falling.ts) on a canvas over the view, in the view's own backdrop
// pixels scaled by --vk. Presentation only.
import { onBeat } from '../../shell/idle';
import { layersOf, layerAt, type Look } from './falling';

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

/** Has the canvas fall: `.fall`'s animation (window.css) gives it its beat, and stops it with the motion setting. */
export function fall(canvas: HTMLCanvasElement, view: HTMLElement, look: Look): void {
  onBeat(canvas, (now) => {
    const ctx = canvas.getContext('2d');
    const { w, h } = fit(canvas, view);
    if (ctx === null) return;
    ctx.fillStyle = getComputedStyle(canvas).color;
    drawFlecks(ctx, look, w, h, now);
  });
}
