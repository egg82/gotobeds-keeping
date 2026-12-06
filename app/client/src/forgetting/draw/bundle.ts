// The bundle on the hearth, after the mock-up's "Burning Lettice's bundle": herbs laid loose on soot-black ground and
// bound in black thread, never a ring, so it cannot read as a cord. Each herb sits in its pixel frame with its cut icon,
// label and what the pencilled fire does to it, and its own Light and Wet; each tie has a knot to cut at its middle. A
// herb the plan would burn is framed charred in amber, the lit one has real fire, the wetted one is darkened; a thread
// the fire would cross is drawn amber, a cut one broken, and a myrtle's one way is an arrowhead on its thread. Each herb
// sits where the case puts it: `x` a percentage of the bundle's width, `y` in em from its top (minigames/forget/layout.py
// checks that no thread runs through a card).
import type { ForgettingView } from '../../api';
import { sprite } from '../../counter/art';
import { el } from '../../counter/dom';
import { captionOf } from '../words';
import { control, type Ui } from './control';

const ICON: Record<string, string> = { reed: 'reed_herb', myrtle: 'myrtle', moss: 'moss' };
const SVG = 'http://www.w3.org/2000/svg';

type Tie = ForgettingView['ties'][number];

/** Where herb `id` sits, as percentages of the bundle's width and height (the threads' drawing space). */
function at(ui: Ui, id: string): [number, number] {
  const h = ui.table.herbs.find((x) => x.id === id);
  return [h?.x ?? 0, ((h?.y ?? 0) / ui.table.height) * 100];
}

/** The way fire may cross `tie` when a myrtle makes it one-way: [from, to], else null. */
export function oneWay(table: ForgettingView, tie: Tie): [string, string] | null {
  const [a = '', b = ''] = tie.herbs;
  for (const [m, n] of [[a, b], [b, a]] as const) {
    const herb = table.herbs.find((h) => h.id === m);
    if (herb?.kind === 'myrtle' && herb.passes_to === n) return [m, n];
    if (herb?.kind === 'myrtle' && herb.catches_from === n) return [n, m];
  }
  return null;
}

function threads(doc: Document, ui: Ui): SVGSVGElement {
  const svg = doc.createElementNS(SVG, 'svg');
  svg.setAttribute('class', 'fg-ties');
  svg.setAttribute('viewBox', '0 0 100 100');
  svg.setAttribute('preserveAspectRatio', 'none');
  svg.setAttribute('aria-hidden', 'true');
  const { via } = ui.hand.reading;
  for (const tie of ui.table.ties) {
    const [a = '', b = ''] = tie.herbs;
    const [x1, y1] = at(ui, a);
    const [x2, y2] = at(ui, b);
    const line = doc.createElementNS(SVG, 'line');
    const fire = via[b] === a || via[a] === b;
    line.setAttribute('class', `tie${fire ? ' fire' : ''}${ui.hand.plan.cut === tie.id ? ' cut' : ''}`);
    for (const [k, v] of [['x1', x1], ['y1', y1], ['x2', x2], ['y2', y2]] as const) line.setAttribute(k, String(v));
    svg.append(line);
    const way = oneWay(ui.table, tie);
    if (way !== null) svg.append(arrow(doc, at(ui, way[0]), at(ui, way[1]), fire));
  }
  return svg;
}

function arrow(doc: Document, [fx, fy]: [number, number], [tx, ty]: [number, number], fire: boolean): SVGPolygonElement {
  const len = Math.hypot(tx - fx, ty - fy) || 1;
  const [ux, uy] = [(tx - fx) / len, (ty - fy) / len];
  const [px, py] = [(fx + tx) / 2 + ux * 9, (fy + ty) / 2 + uy * 9];
  const [bx, by] = [px - ux * 4, py - uy * 4];
  const head = doc.createElementNS(SVG, 'polygon');
  head.setAttribute('class', `way${fire ? ' fire' : ''}`);
  head.setAttribute('points', `${px},${py} ${bx - uy * 2.4},${by + ux * 2.4} ${bx + uy * 2.4},${by - ux * 2.4}`);
  return head;
}

function knot(doc: Document, ui: Ui, tie: Tie): HTMLElement {
  const [a = '', b = ''] = tie.herbs;
  const [x1, y1] = at(ui, a);
  const [x2, y2] = at(ui, b);
  const cut = ui.hand.plan.cut === tie.id;
  const names = tie.herbs.map((h) => ui.table.herbs.find((x) => x.id === h)?.short ?? h).join(' and ');
  const button = control(doc, ui, { kind: 'cut', tie: tie.id }, `tie-${tie.id}`, `fg-knot${cut ? ' cut' : ''}`, cut ? '×' : '');
  button.setAttribute('aria-label', cut ? `The tie between ${names}, cut: tie it again` : `Cut the tie between ${names}`);
  button.style.left = `${((x1 + x2) / 2).toFixed(2)}%`;
  button.style.top = `${((y1 + y2) / 2).toFixed(2)}%`;
  return button;
}

/** A herb's Light or Wet: pressed while set, and tapping it again takes it back. */
function tool(doc: Document, ui: Ui, action: { kind: 'light' | 'wet'; herb: string }, set: boolean, word: string,
  short: string): HTMLButtonElement {
  const button = control(doc, ui, action, `${action.kind}-${action.herb}`, `fg-do${set ? ' set' : ''}`, word);
  button.setAttribute('aria-pressed', String(set));
  button.setAttribute('aria-label', `${word} ${short}`);
  return button;
}

/** A short black thread end hanging from the lower edge of the herb the household will light, drawn in code: the keeper only leaves the end. */
function looseEnd(doc: Document): SVGSVGElement {
  const svg = doc.createElementNS(SVG, 'svg');
  svg.setAttribute('class', 'fg-loose');
  svg.setAttribute('viewBox', '0 0 8 12');
  svg.setAttribute('aria-hidden', 'true');
  const end = doc.createElementNS(SVG, 'path');
  end.setAttribute('d', 'M6 0 C6 3 2 5 3 8 C3.5 9.5 1 10.5 0.5 12');
  svg.append(end);
  return svg;
}

/** A pale curl of smoke over a herb that would burn when the household lights the bundle, drawn in code. */
function smokeCurl(doc: Document): SVGSVGElement {
  const svg = doc.createElementNS(SVG, 'svg');
  svg.setAttribute('class', 'fg-smoke');
  svg.setAttribute('viewBox', '0 0 12 18');
  svg.setAttribute('aria-hidden', 'true');
  const curl = doc.createElementNS(SVG, 'path');
  curl.setAttribute('d', 'M6 18 C1 14 11 10 6 6 C4 4 6 2 8 0');
  svg.append(curl);
  return svg;
}

function pad(doc: Document, ui: Ui, h: ForgettingView['herbs'][number]): HTMLElement {
  const { plan, reading } = ui.hand;
  const lit = plan.light === h.id && reading.burnt.includes(h.id);
  const burns = reading.burnt.includes(h.id);
  const wet = plan.wet === h.id ? 'wet' : '';
  const icon = sprite(doc, 'icons', h.icon ?? ICON[h.kind] ?? 'reed_herb', 'fg-icon', 'var(--iu)');
  if (ui.table.everyday) {
    const day = el(doc, 'span', `fg-pad ${wet}`, icon);
    if (plan.light === h.id) day.append(looseEnd(doc));
    if (burns) day.append(smokeCurl(doc));
    return day;
  }
  const night = el(doc, 'span', `fg-pad ${lit ? 'lit' : burns ? 'char' : wet}`, icon);
  if (lit) night.append(el(doc, 'span', 'sprite fg-fire'));
  return night;
}

function herb(doc: Document, ui: Ui, h: ForgettingView['herbs'][number]): HTMLElement {
  const { plan, reading } = ui.hand;
  const burns = reading.burnt.includes(h.id);
  const caption = captionOf(ui.table, plan, reading, h.id);
  const light = ui.table.everyday ? 'Loose end' : 'Light';
  const tools = [tool(doc, ui, { kind: 'light', herb: h.id }, plan.light === h.id, light, h.short)];
  if (h.kind !== 'moss') tools.push(tool(doc, ui, { kind: 'wet', herb: h.id }, plan.wet === h.id, 'Wet', h.short));
  const card = el(doc, 'div', `fg-herb${burns ? ' burns' : ''}`, pad(doc, ui, h),
    el(doc, 'span', 'cap', el(doc, 'b', '', h.short), caption), el(doc, 'span', 'fg-tools', ...tools));
  card.style.left = `${h.x}%`;
  card.style.top = `${h.y}em`;
  return card;
}

export function drawBundle(doc: Document, ui: Ui): HTMLElement {
  const bundle = el(doc, 'div', 'fg-bundle', threads(doc, ui));
  bundle.style.setProperty('--height', String(ui.table.height));
  bundle.append(...ui.table.ties.map((t) => knot(doc, ui, t)), ...ui.table.herbs.map((h) => herb(doc, ui, h)));
  bundle.setAttribute('role', 'group');
  bundle.setAttribute('aria-label', 'The bundle');
  return bundle;
}
