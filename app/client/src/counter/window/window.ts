// The window onto the causeway: the layered view (room/view.ts) under the window frame sprite. The light, the fog and the
// day or dusk backdrop follow the hour (room/hour.ts), never the wall clock; the props' colours and the weather follow
// the calendar's season and weather (room/season.ts), and the sill's piece is the room's dressing (room/dressing.ts): a
// season's piece, or the lamp set in the window, which shines. The church door at its edge carries the water mark
// (room/chalk.ts). On a clear morning a still figure stands at each post the server names, drawn at that post's depth so
// the nearer fog bands drift across it; the window never says who it is. Figures at one post stand a sprite's width apart.
// A scene's view from the back door (counter/backdrop.ts) adds the step across the foreground, any figure at post 0 on it.
import type { ChalkView } from '../../api';
import { el } from '../dom';
import { sprite } from '../art';
import type { Hour } from '../room/hour';
import { propId, weathered, type Sky } from '../room/season';
import { artOf } from '../room/dressing';
import { depths, type Depth } from '../room/view';
import { lookOf } from '../room/falling';
import { fall } from '../room/weatherdraw';
import { drawCrowd, drawDoor } from '../room/chalk';

/** What the view shows besides the hour and the sky. `labelled`: each post carries its number (the window sheet). `step`:
 * the view is from the back door, so its step crosses the foreground and a figure at post 0 stands on it. */
export interface Outlook {
  chalk: ChalkView | null;
  figures: number[];
  labelled?: boolean;
  step?: boolean;
}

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

function layer(doc: Document, depth: Depth, sky: Sky, outlook: Outlook): HTMLElement[] {
  const at = { b: depth.bottom, edge: depth.edge, s: depth.scale };
  const props = depth.props.map((p) => placed(sprite(doc, 'scenery', propId(p.id, sky), 'prop', 'var(--ps)'), { b: depth.bottom, dx: p.side * (depth.edge + p.out), s: depth.scale }));
  const here = outlook.figures.includes(depth.post);
  const standing = outlook.figures.filter((p) => p === depth.post).length;
  const out = [band(doc, depth), ...props, placed(sprite(doc, 'scenery', 'post', 'post', 'var(--ps)'), at)];
  if (outlook.labelled === true) out.push(placed(el(doc, 'span', here ? 'postn here' : 'postn', String(depth.post)), at));
  for (let n = 0; n < standing; n++) out.push(placed(sprite(doc, 'scenery', 'figure', 'figure', 'var(--fs)'), { ...at, n }));
  return out;
}

/** The post a figure at the back step names; the window's own glass never sees it. */
const BACK_STEP = 0;

/** The back step across the foreground, in the planks of the shop's floor, and a figure standing on it for each given. */
function onStep(doc: Document, standing: number): HTMLElement[] {
  const figures = Array.from({ length: standing }, (_, n) =>
    placed(sprite(doc, 'scenery', 'figure', 'figure at-step', 'var(--fs)'), { n, of: standing }));
  return [el(doc, 'span', 'step-sill'), ...figures];
}

/** The layered view alone, for the window's glass or the window sheet's pane. */
export function drawView(doc: Document, hour: Hour, sky: Sky, outlook: Outlook): HTMLElement {
  const view = el(doc, 'span', hour.dusk ? 'view dusk' : 'view', el(doc, 'span', 'bd'));
  const air = weathered(hour.fog, hour.light, sky);
  view.style.setProperty('--fog', String(air.fog));
  view.style.setProperty('--light', String(air.light));
  for (const depth of depths()) view.append(...layer(doc, depth, sky, outlook));
  if (outlook.step === true) view.append(...onStep(doc, outlook.figures.filter((p) => p === BACK_STEP).length));
  if (outlook.chalk !== null) view.append(drawDoor(doc, outlook.chalk), ...drawCrowd(doc, outlook.chalk));
  const look = lookOf(sky.weather);
  if (look !== null) {
    const canvas = el(doc, 'canvas', `fall ${look.kind}`);
    view.append(canvas);
    fall(canvas, view, look);
  }
  return view;
}

/** The piece on the sill: a lamp stands as a scene's does, shining (counter/backdrop.css); any other at the view's scale. */
function onSill(doc: Document, piece: string): HTMLElement {
  const [kind, id] = artOf(piece);
  if (kind === 'icons') return el(doc, 'span', 'scene-lamp sill-lamp', sprite(doc, kind, id, '', 'var(--lk)'));
  return sprite(doc, kind, id, 'sill grade', 'var(--vk)');
}

export function drawWindow(doc: Document, hour: Hour, sky: Sky, outlook: Outlook = { chalk: null, figures: [] },
  sill: string | null = null): HTMLElement {
  const win = el(doc, 'div', 'win', drawView(doc, hour, sky, outlook), sprite(doc, 'props', 'window_frame', 'frame grade', 'var(--wu)'));
  if (sill !== null) win.append(onSill(doc, sill));
  win.dataset['stage'] = String(hour.stage);
  win.dataset['season'] = sky.season ?? '';
  win.dataset['weather'] = sky.weather ?? '';
  win.setAttribute('role', 'img');
  win.setAttribute('aria-label', 'The window, onto the fen');
  return win;
}
