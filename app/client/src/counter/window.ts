// The window onto the causeway: the layered view (room/view.ts) under the window frame sprite. The light, the fog and the
// day or dusk backdrop follow the hour (room/hour.ts), never the wall clock; the props' colours, the weather and the
// sill's piece follow the calendar's season and weather (room/season.ts). The church door at its edge carries the water mark
// (room/chalk.ts).
import type { ChalkView } from '../api';
import { el } from './dom';
import { sprite } from './art';
import type { Hour } from './room/hour';
import { propId, sillOf, weathered, type Sky } from './room/season';
import { depths, type Depth } from './room/view';
import { lookOf } from './room/falling';
import { fall } from './room/weatherdraw';
import { drawDoor } from './room/chalk';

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

function layer(doc: Document, depth: Depth, sky: Sky): HTMLElement[] {
  const props = depth.props.map((p) => placed(sprite(doc, 'scenery', propId(p.id, sky), 'prop', 'var(--ps)'), { b: depth.bottom, dx: p.side * (depth.edge + p.out), s: depth.scale }));
  const post = placed(sprite(doc, 'scenery', 'post', 'post', 'var(--ps)'), { b: depth.bottom, edge: depth.edge, s: depth.scale });
  return [band(doc, depth), ...props, post];
}

export function drawWindow(doc: Document, hour: Hour, sky: Sky, chalk: ChalkView | null = null): HTMLElement {
  const view = el(doc, 'span', hour.dusk ? 'view dusk' : 'view', el(doc, 'span', 'bd'));
  const air = weathered(hour.fog, hour.light, sky);
  view.style.setProperty('--fog', String(air.fog));
  view.style.setProperty('--light', String(air.light));
  for (const depth of depths()) view.append(...layer(doc, depth, sky));
  if (chalk !== null) view.append(drawDoor(doc, chalk));
  const look = lookOf(sky.weather);
  if (look !== null) {
    const canvas = el(doc, 'canvas', `fall ${look.kind}`);
    view.append(canvas);
    fall(canvas, view, look);
  }
  const win = el(doc, 'div', 'win', view, sprite(doc, 'props', 'window_frame', 'frame grade', 'var(--wu)'));
  const sill = sillOf(sky);
  if (sill !== null) win.append(sprite(doc, 'scenery', sill, 'sill grade', 'var(--vk)'));
  win.dataset['stage'] = String(hour.stage);
  win.dataset['season'] = sky.season ?? '';
  win.dataset['weather'] = sky.weather ?? '';
  win.setAttribute('role', 'img');
  win.setAttribute('aria-label', 'The window, onto the fen');
  return win;
}
