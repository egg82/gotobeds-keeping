// The talk slip: the speaker's name, one line of speech, and a control that goes on to the next. Nothing here is timed:
// the player advances, and the whole line is there at once.
import type { LineView } from '../../api';
import { el } from '../dom';
import { atEnd, pointsOf, type Talk } from './talk';
import { actionButton, region, type ActionId } from '../../actions/vocabulary';

/** A span of the line: plain text, or, where the span points at diagnosis pieces, a marked link keyed on those fields. */
function spanNode(doc: Document, span: LineView['spans'][number]): Node {
  const points = pointsOf(span);
  if (points === null) return doc.createTextNode(span.text);
  const mark = el(doc, 'mark', 'linked', span.text);
  mark.dataset['points'] = points;
  return mark;
}

function pips(doc: Document, total: number, index: number): HTMLElement {
  const row = el(doc, 'span', 'pips');
  row.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < total; i++) row.append(el(doc, 'i', i <= index ? 'on' : ''));
  return row;
}

/** How the last line's "Go on" is drawn when it does more than advance: as `action` (a done slot's pass), lit by a step. */
export interface Finishing {
  action: ActionId;
  lit: boolean;
}

/** `idle` is what an empty slip says (null: nothing, before there is a counter to speak of). */
export function drawSlip(doc: Document, talk: Talk, index: number, onAdvance: () => void, idle: string | null,
  finish: ((control: HTMLElement) => void) | null = null, as: Finishing = { action: 'go_on', lit: false }): HTMLElement {
  const item = talk.items[index];
  const last = as.lit ? 'obj go target' : 'obj go';
  if (item === undefined) {
    const empty = el(doc, 'div', 'slip empty narration', ...(idle === null ? [] : [el(doc, 'p', 'line', idle)]));
    if (finish !== null) empty.append(region(el(doc, 'div', 'foot', actionButton(doc, as.action, {}, last, finish)), 'foot'));
    return empty;
  }
  const speaker = item.line.speaker;
  const slip = el(doc, 'div', speaker.kind === 'shop' ? 'slip narration' : 'slip');
  slip.dataset['line'] = item.line.id;
  if (speaker.name !== null) slip.append(el(doc, 'b', 'who', speaker.name));
  slip.append(el(doc, 'p', 'line', ...item.line.spans.map((s) => spanNode(doc, s))));
  const foot = region(el(doc, 'div', 'foot'), 'foot');
  if (talk.items.length > 1) foot.append(pips(doc, talk.items.length, index));
  if (!atEnd(talk, index)) foot.append(actionButton(doc, 'go_on', {}, 'obj go', () => onAdvance()));
  else if (finish !== null) foot.append(actionButton(doc, as.action, {}, last, finish));
  slip.append(foot);
  return slip;
}
