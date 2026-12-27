// The note of a promise that lapsed, on the wall through the first played day after it (the API's `lapsed`): told from
// the open notes by its words, its struck-out remedy and its dashed edge, and offering nothing.
import type { LapsedNoteView } from '../../api';
import { el } from '../dom';
import { dayText } from '../facts';

export function drawLapsed(doc: Document, entry: LapsedNoteView): HTMLElement {
  const li = el(doc, 'li', 'note lapsed', el(doc, 'b', 'who', entry.villager.name), el(doc, 'span', 'broken', 'Promise broken'),
    el(doc, 'span', 'owes', entry.remedy.name), el(doc, 'span', 'due', `Was due ${dayText(entry.due)}`),
    el(doc, 'span', 'needs', `${entry.villager.called} came back for it, and there was none.`));
  li.dataset['visit'] = entry.visit;
  return li;
}
