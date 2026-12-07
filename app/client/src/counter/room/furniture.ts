// The front room's own art on the wall, at the room's one scale (--ru, counter/scale.ts): the beam across the top, the
// corner at the right (the herb cabinet, the chair under its peg, the stove, the door with its lintel, its notice and the
// apron on its hook) with herb bunches hung from the beam over it, and between the window and the corner the chest, the
// herb pot and a bay of wall shelves over two standing pots. What the story moves stands in a place of the room's
// dressing (room/dressing.ts). Nothing here is a control; it lies under the window and the stove's coals.
import { sprite } from '../art';
import { el } from '../dom';
import { placed, type Dressing } from './dressing';

const room = (doc: Document, id: string, cls: string): HTMLElement => sprite(doc, 'room', id, cls, 'var(--ru)');

/** The door, its lintel board over it, the notice pinned to it, the hook on its face and what hangs from the hook. */
function door(doc: Document, d: Dressing | null): HTMLElement {
  return el(doc, 'div', 'rm-door', room(doc, 'lintel', 'rm-lintel wood'), room(doc, 'door', 'rm-leaf door-wood'),
    ...placed(doc, d, 'door.notice', null, 'rm-notice paper'), room(doc, 'hook', 'rm-hook'),
    ...placed(doc, d, 'door.hook', 'apron_blue', 'rm-apron cloth'));
}

/** The chair, and the peg on the wall over it with what hangs there. */
function seat(doc: Document, d: Dressing | null): HTMLElement {
  return el(doc, 'span', 'rm-seat', ...placed(doc, d, 'corner.chair', 'chair_side', 'stand chair'),
    ...placed(doc, d, 'corner.peg', null, 'rm-coat cloth'), room(doc, 'hook', 'rm-peg'));
}

/** The corner: cabinet, chair and stove standing on the wall's foot beside the door, the bunches hung over them. */
function corner(doc: Document, stove: HTMLElement, d: Dressing | null): HTMLElement {
  const bunches = el(doc, 'div', 'rm-bunches', ...['herb_bunch_b', 'herb_bunch_a', 'herb_bunch_b', 'herb_bunch_a']
    .map((id) => room(doc, id, 'herb')));
  return el(doc, 'div', 'rm-corner', bunches, room(doc, 'herb_cabinet', 'stand door-wood'), seat(doc, d), stove, door(doc, d));
}

/** A short shelf: its bare board, and the piece in `place` standing on it. */
function ledge(doc: Document, d: Dressing | null, place: string, fallback: string | null): HTMLElement {
  return el(doc, 'span', 'rm-ledge', ...placed(doc, d, place, fallback, 'jars'), room(doc, 'shelf_plank', 'jars'));
}

/** Between the window and the corner: the chest and the herb pot, and the shelves over the two pots. */
function dressing(doc: Document, d: Dressing | null): HTMLElement {
  const shelves = el(doc, 'div', 'rm-shelves', room(doc, 'wallshelf_a', 'jars'), ...placed(doc, d, 'wall.shelf', 'wallshelf_c', 'jars'),
    ledge(doc, d, 'wall.cups', null), room(doc, 'wallshelf_d', 'jars rm-wide'), ledge(doc, d, 'wall.jar', 'linctus_jar'));
  const bay = el(doc, 'div', 'rm-bay', shelves, room(doc, 'sack_pot', 'stand pot'), room(doc, 'open_pot', 'stand pot'));
  return el(doc, 'div', 'rm-dress', el(doc, 'div', 'rm-group', room(doc, 'chest', 'stand wood'), room(doc, 'herb_pot', 'stand pot')), bay);
}

/** The counter's front edge by the candle: what the story leaves there, the books and the brown bottles. The open wood
 * behind it is the stock's. */
export function drawCounterThings(doc: Document, d: Dressing | null): HTMLElement {
  return el(doc, 'div', 'rm-things', ...placed(doc, d, 'counter.mid_a', null, 'stand jars'),
    ...placed(doc, d, 'counter.mid_b', null, 'stand wood'), ...placed(doc, d, 'counter.cups', null, 'stand jars'),
    ...placed(doc, d, 'counter.books', 'book_stack', 'stand wood'), room(doc, 'bottles_brown', 'stand jars'));
}

/** The front room's art, laid over the wall's tiles and under everything else in the band. */
export function drawFurniture(doc: Document, stove: HTMLElement, d: Dressing | null): HTMLElement {
  return el(doc, 'div', 'room-art', el(doc, 'span', 'rm-beam'), dressing(doc, d), corner(doc, stove, d), el(doc, 'span', 'rm-light window'),
    el(doc, 'span', 'rm-light stove-light'));
}
