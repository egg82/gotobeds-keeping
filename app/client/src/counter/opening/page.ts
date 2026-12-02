// The opening's lines as a page: every line read so far stays above the one being read, so the player sees where they are.
// The slip's frame and type (talk/talk.css) carry the page; nothing is timed, and a tap goes on.
import type { LineView } from '../../api';
import { actionButton, region } from '../../actions/vocabulary';
import { el } from '../dom';

/** The last line has no "Go on": `finish` is the button the caller closes the opening with there. */
export function drawPage(doc: Document, lines: LineView[], index: number, onAdvance: () => void, finish: HTMLElement | null): HTMLElement {
  const page = el(doc, 'div', 'slip narration opening-page');
  const read = lines.slice(0, index + 1).map((line, i) => {
    const p = el(doc, 'p', i === index ? 'line now' : 'line said', line.spans.map((s) => s.text).join(''));
    p.dataset['line'] = line.id;
    return p;
  });
  const foot = region(el(doc, 'div', 'foot'), 'foot');
  foot.append(finish ?? actionButton(doc, 'go_on', {}, 'obj go', onAdvance));
  page.append(...read, foot);
  page.setAttribute('aria-live', 'polite');
  return page;
}
