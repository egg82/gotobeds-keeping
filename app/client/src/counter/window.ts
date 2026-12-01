// The window onto the causeway: the layered view (room/view.ts) under the window frame sprite. The light, the fog and the
// day or dusk backdrop follow the hour (room/hour.ts), never the wall clock.
import { el } from './dom';
import { sprite } from './art';
import type { Hour } from './room/hour';
import { depths, type Depth } from './room/view';

function placed(node: HTMLElement, vars: Record<string, number>): HTMLElement {
  for (const [name, value] of Object.entries(vars)) node.style.setProperty(`--${name}`, value.toFixed(2));
  return node;
}

function band(doc: Document, depth: Depth): HTMLElement {
  const f = depth.fog;
  const node = placed(el(doc, 'span', `fog ${f.layer}`), { b: f.bottom, h: f.height, w: f.weight });
  node.style.animationDuration = `${f.seconds}s`;
  return node;
}

function layer(doc: Document, depth: Depth): HTMLElement[] {
  const props = depth.props.map((p) => placed(sprite(doc, 'scenery', p.id, 'prop', 'var(--ps)'), { b: depth.bottom, dx: p.side * (depth.edge + p.out), s: depth.scale }));
  const post = placed(sprite(doc, 'scenery', 'post', 'post', 'var(--ps)'), { b: depth.bottom, edge: depth.edge, s: depth.scale });
  return [band(doc, depth), ...props, post];
}

export function drawWindow(doc: Document, hour: Hour): HTMLElement {
  const view = el(doc, 'span', hour.dusk ? 'view dusk' : 'view', el(doc, 'span', 'bd'));
  view.style.setProperty('--fog', String(hour.fog));
  view.style.setProperty('--light', String(hour.light));
  for (const depth of depths()) view.append(...layer(doc, depth));
  const win = el(doc, 'div', 'win', view, sprite(doc, 'props', 'window_frame', 'frame grade', 'var(--wu)'));
  win.dataset['stage'] = String(hour.stage);
  win.setAttribute('role', 'img');
  win.setAttribute('aria-label', 'The window, onto the fen');
  return win;
}
