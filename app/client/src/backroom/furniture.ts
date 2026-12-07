// The back room's own art at the room's one scale (--ru, counter/scale.ts), behind the rings: the open pot under the
// window, the drying rack hung with herbs, the cauldron and the barrel, and in the right corner the crates and the
// hearth; on the work table the mortar, the glowing jar, a book and the glass bottles, and what the story lays there.
// The crates and the table's piece stand in places of the room's dressing (counter/room/dressing.ts). None of it is a
// control.
import { sprite } from '../counter/art';
import { el } from '../counter/dom';
import { placed, type Dressing } from '../counter/room/dressing';

const room = (doc: Document, id: string, cls: string): HTMLElement => sprite(doc, 'room', id, cls, 'var(--ru)');

/** The drying rack with three bunches hung along its bar. */
function rack(doc: Document): HTMLElement {
  const bunches = el(doc, 'span', 'rm-rack-herbs', ...['herb_bunch_a', 'herb_bunch_b', 'herb_bunch_a'].map((id) => room(doc, id, 'herb')));
  return el(doc, 'span', 'rm-rack', room(doc, 'drying_rack', 'stand wood'), bunches);
}

/** The floor of the back wall, behind the rings. */
export function drawBackFurniture(doc: Document, d: Dressing | null): HTMLElement {
  return el(doc, 'div', 'room-art back-art',
    el(doc, 'div', 'rm-under-win', room(doc, 'open_pot', 'stand pot')),
    el(doc, 'div', 'rm-floor', rack(doc), room(doc, 'cauldron', 'stand iron'), room(doc, 'barrel', 'stand wood')),
    el(doc, 'div', 'rm-hearth-corner', ...placed(doc, d, 'back.crates', 'crates', 'stand wood'),
      room(doc, 'hearth', 'stand hearth')),
    el(doc, 'span', 'rm-light hearth-light'));
}

/** The work table's things, left of the candle. */
export function drawTableThings(doc: Document, d: Dressing | null): HTMLElement {
  return el(doc, 'div', 'rm-table', room(doc, 'mortar', 'stand stone'), room(doc, 'glow_jar', 'stand lit-jar'),
    room(doc, 'books', 'stand wood'), room(doc, 'glass_bottles', 'stand jars'), ...placed(doc, d, 'back.table', null, 'stand wood'));
}
