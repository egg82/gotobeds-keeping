// The talk slip: the speaker's name, one line of speech, and a control that goes on to the next. Nothing here is timed:
// the player advances, and the whole line is there at once.
import type { LineView } from '../../api';
import { el } from '../dom';
import { atEnd, pagerOf, pointsOf, type Talk } from './talk';
import { actionButton, region } from '../../actions/vocabulary';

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

/** The foot's advance reads "Go on", or, on the card before a line with an `act`, those words: the same advance, the same
 * place. `idle` is what an empty slip says (null: nothing, before there is a counter to speak of). `finish` is the last line's
 * "Go on", which never ends the slot; with none the last line has no control. */
export function drawSlip(doc: Document, talk: Talk, index: number, onAdvance: () => void, idle: string | null,
  finish: ((control: HTMLElement) => void) | null = null): HTMLElement {
  const item = talk.items[index];
  if (item === undefined) return el(doc, 'div', 'slip empty narration', ...(idle === null ? [] : [el(doc, 'p', 'line', idle)]));
  const speaker = item.line.speaker;
  const slip = el(doc, 'div', speaker.kind === 'shop' ? 'slip narration' : 'slip');
  slip.dataset['line'] = item.line.id;
  if (speaker.name !== null) slip.append(el(doc, 'b', 'who', speaker.name));
  const hand = item.line.hand === 'ebba' ? ' ebba' : '';  // a line in Ebba's hand: her notes' slanted violet face, no portrait
  slip.append(el(doc, 'p', `line${hand}`, ...item.line.spans.map((s) => spanNode(doc, s))));
  const foot = region(el(doc, 'div', 'foot'), 'foot');
  const pager = pagerOf(talk, index);
  if (pager.total > 1) foot.append(pips(doc, pager.total, pager.at));
  const act = talk.items[index + 1]?.line.act;  // the card before an ending's act names it on the same advance
  if (!atEnd(talk, index)) foot.append(actionButton(doc, 'go_on', act == null ? {} : { act }, 'obj go', () => onAdvance()));
  else if (finish !== null) foot.append(actionButton(doc, 'go_on', {}, 'obj go', finish));
  slip.append(foot);
  return slip;
}
