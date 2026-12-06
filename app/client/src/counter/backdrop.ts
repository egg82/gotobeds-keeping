// The picture behind a scene's line, from the line's own fields, never its words: its backdrop, the posts its still
// figures stand at, and its light. The counter is the room itself, so a counter line draws only its light over it, or
// nothing; a window line is the window sheet's causeway view; a step line is that causeway from the back door, its step in
// the foreground; a front line is the shop seen from outside, as the front page draws it, its door standing open. The light
// sets the view's hour (room/hour.ts) in place of the slot's, and a lamp stands on the sill. A pane fades in once over
// the room; one that takes over from a picture outside (window, step, front) shows at once, so the room never shows
// through between two pictures outside it.
import './backdrop.css';
import type { LineView } from '../api';
import { sprite } from './art';
import { el } from './dom';
import type { Counter } from './facts';
import { hourOf, lightHour } from './room/hour';
import { skyOf } from './room/season';
import { drawView } from './window/window';
import { BACKDROP, viewScale } from './window/window-sheet';
import { laneFor } from '../front/geometry';
import { drawLane } from '../front/lane';

export type Picture = Pick<LineView, 'backdrop' | 'figures' | 'light'>;

const OUTSIDE: readonly string[] = ['window', 'step', 'front'];

/** Marks `next` to show without fading in when the pane it takes over from, `shown`, is a picture outside the room. */
export function takeOver(next: HTMLElement | null, shown: HTMLElement | null | undefined): void {
  if (next !== null && OUTSIDE.includes(shown?.dataset['backdrop'] ?? '')) next.classList.add('scene-held');
}

/** The pane for `line`'s picture, carrying `cls` beside its own classes; null when the line names none. */
export function drawBackdrop(doc: Document, counter: Counter, line: Picture | null, cls: string): HTMLElement | null {
  const backdrop = line?.backdrop ?? null;
  const light = line?.light ?? null;
  if (line === null || backdrop === null || (backdrop === 'counter' && light === null)) return null;
  const pane = el(doc, 'div', `scene-pane ${cls}`);
  pane.dataset['backdrop'] = backdrop;
  pane.dataset['light'] = light ?? '';
  pane.setAttribute('aria-hidden', 'true');
  if (backdrop === 'window' || backdrop === 'step') {
    const sky = skyOf(counter.day);
    const hour = light === null ? hourOf(counter.slot) : lightHour(light);
    pane.classList.add('wv-pane');
    pane.append(drawView(doc, hour, sky, { chalk: null, figures: line.figures, step: backdrop === 'step' }));
    pane.dataset['season'] = sky.season ?? '';
    pane.dataset['weather'] = sky.weather ?? '';
  }
  if (light === 'lamp' && backdrop === 'window') {
    pane.append(el(doc, 'span', 'scene-lamp', sprite(doc, 'icons', 'lantern', '', 'var(--lk)')));
  }
  return pane;
}

/** The view's whole-number scale in a scene at the counter: the one that covers the pane's width, so the nearest post
 * and any figure at it stay in view on a narrow screen, where covering the height would crop them off the sides. */
export function sceneScale(width: number): number {
  return Math.max(1, Math.ceil(width / BACKDROP));
}

/** What needs the pane's size, set once it is in the page: the view's whole-number scale, or the lane laid out to fill it. */
export function fitBackdrop(pane: HTMLElement | null): void {
  if (pane === null) return;
  const w = pane.clientWidth, h = pane.clientHeight;
  pane.style.setProperty('--vk', String(pane.classList.contains('counter-view') ? sceneScale(w) : viewScale(w, h)));
  if (pane.dataset['backdrop'] !== 'front') return;
  const light = pane.dataset['light'] ?? '';
  const look = { lit: light !== 'dawn', heavyFog: light === 'dawn', doorFrame: 3 };
  pane.replaceChildren(el(pane.ownerDocument, 'div', 'lane', ...drawLane(pane.ownerDocument, laneFor(w, h), look)));
}
