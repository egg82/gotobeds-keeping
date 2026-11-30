// The window onto the causeway: a flat sky, fen props from the outdoor tileset, and fog drifting between them, under
// the window frame sprite. The light follows the slot (explicit id), never the wall clock.
import { el } from './dom';
import { sprite } from './art';

const LIGHT: Record<string, string> = { morning: 'bright', afternoon: 'dim', night: 'dark' };

function fog(doc: Document, depth: 'far' | 'mid' | 'near'): HTMLElement {
  return el(doc, 'span', `fog ${depth}`);
}

function placed(node: HTMLElement, left: string, bottom: string): HTMLElement {
  node.style.left = left;
  node.style.bottom = bottom;
  return node;
}

export function drawWindow(doc: Document, slotId: string | null): HTMLElement {
  const glass = el(doc, 'span', 'glass');
  glass.append(
    placed(sprite(doc, 'scenery', 'fen_tree', 'prop', 'var(--su)'), '12%', '34%'),
    fog(doc, 'far'),
    placed(sprite(doc, 'scenery', 'post', 'prop', 'var(--su)'), '58%', '30%'),
    placed(sprite(doc, 'scenery', 'fen_stump_a', 'prop', 'var(--su)'), '72%', '22%'),
    fog(doc, 'mid'),
    placed(sprite(doc, 'scenery', 'post', 'prop', 'var(--su)'), '40%', '14%'),
    placed(sprite(doc, 'scenery', 'fen_tuft_a', 'prop', 'var(--su)'), '8%', '4%'),
    fog(doc, 'near'),
  );
  const win = el(doc, 'div', `win ${LIGHT[slotId ?? ''] ?? 'bright'}`, glass, sprite(doc, 'props', 'window_frame', 'frame grade', 'var(--wu)'));
  win.setAttribute('role', 'img');
  win.setAttribute('aria-label', 'The window, onto the fen');
  return win;
}
