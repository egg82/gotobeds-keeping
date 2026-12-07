// The front room's own art on the wall, at the room's one scale (--ru, counter/scale.ts): the beam across the top, the
// corner at the right (the herb cabinet, the chair, the stove, the door with its lintel and the apron on its hook) with
// herb bunches hung from the beam over it, and between the window and the corner the chest, the herb pot and a bay of
// wall shelves over two standing pots. Nothing here is a control; it lies under the window and the stove's coals.
import { sprite } from '../art';
import { el } from '../dom';

const room = (doc: Document, id: string, cls: string): HTMLElement => sprite(doc, 'room', id, cls, 'var(--ru)');

/** The door, its lintel board over it, the hook on its face and the blue apron hanging from the hook. */
function door(doc: Document): HTMLElement {
  return el(doc, 'div', 'rm-door', room(doc, 'lintel', 'rm-lintel wood'), room(doc, 'door', 'rm-leaf door-wood'),
    room(doc, 'hook', 'rm-hook'), room(doc, 'apron_blue', 'rm-apron cloth'));
}

/** The corner: cabinet, chair and stove standing on the wall's foot beside the door, the bunches hung over them. */
function corner(doc: Document, stove: HTMLElement): HTMLElement {
  const bunches = el(doc, 'div', 'rm-bunches', ...['herb_bunch_b', 'herb_bunch_a', 'herb_bunch_b', 'herb_bunch_a']
    .map((id) => room(doc, id, 'herb')));
  return el(doc, 'div', 'rm-corner', bunches, room(doc, 'herb_cabinet', 'stand door-wood'), room(doc, 'chair_side', 'stand chair'),
    stove, door(doc));
}

/** Between the window and the corner: the chest and the herb pot, and the shelves over the two pots. */
function dressing(doc: Document): HTMLElement {
  const shelves = el(doc, 'div', 'rm-shelves', room(doc, 'wallshelf_a', 'jars'), room(doc, 'wallshelf_b', 'jars'),
    room(doc, 'wallshelf_d', 'jars rm-wide'));
  const bay = el(doc, 'div', 'rm-bay', shelves, room(doc, 'sack_pot', 'stand pot'), room(doc, 'open_pot', 'stand pot'));
  return el(doc, 'div', 'rm-dress', el(doc, 'div', 'rm-group', room(doc, 'chest', 'stand wood'), room(doc, 'herb_pot', 'stand pot')), bay);
}

/** The counter top's own few things by the candle: a stack of books and the brown bottles. */
export function drawCounterThings(doc: Document): HTMLElement {
  return el(doc, 'div', 'rm-things', room(doc, 'book_stack', 'stand wood'), room(doc, 'bottles_brown', 'stand jars'));
}

/** The front room's art, laid over the wall's tiles and under everything else in the band. */
export function drawFurniture(doc: Document, stove: HTMLElement): HTMLElement {
  return el(doc, 'div', 'room-art', el(doc, 'span', 'rm-beam'), dressing(doc), corner(doc, stove), el(doc, 'span', 'rm-light window'),
    el(doc, 'span', 'rm-light stove-light'));
}
