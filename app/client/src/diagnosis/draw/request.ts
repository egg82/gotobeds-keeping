// What she asked, as the visit's lines read it, with the guided step's linked phrases lit and the face beside it.
// Phrases link to pieces through each span's `points_at` field; nothing here reads the words.
import type { CounterView, LineView } from '../../api';
import { drawPortrait } from '../../counter/portrait';
import { el } from '../../counter/dom';
import { pointsOf } from '../../counter/talk/talk';
import { lights, type Piece, type Step } from '../guide/engine';

type Span = LineView['spans'][number];

function spanNode(doc: Document, span: Span, step: Step | null): Node {
  const points = pointsOf(span);
  if (points === null) return doc.createTextNode(span.text);
  const mark = el(doc, 'mark', lights(step, span.points_at as Piece[]) ? 'linked lit' : 'linked', span.text);
  mark.dataset['points'] = points;
  return mark;
}

/** The cue of a lit phrase, so the portrait plays it while the step is about that phrase. */
function litCue(visit: CounterView, step: Step | null): string | null {
  for (const line of visit.lines) {
    const lit = line.spans.find((s) => lights(step, s.points_at as Piece[]) && s.cue !== null);
    if (lit !== undefined) return lit.cue;
  }
  return null;
}

export function drawRequest(doc: Document, visit: CounterView, step: Step | null): HTMLElement {
  const said = visit.lines.filter((l) => l.speaker.kind === 'villager');
  const lines = said.map((line) => el(doc, 'p', 'line', ...line.spans.map((s) => spanNode(doc, s, step))));
  return el(doc, 'div', 'dx-request', drawPortrait(doc, visit.who[0] ?? null, litCue(visit, step)), el(doc, 'div', 'said', ...lines));
}
