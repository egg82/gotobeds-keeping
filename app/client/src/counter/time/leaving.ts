// A visitor seen out of the slot a command ended. The lines the server marks `in_ended_slot` are read in the room the
// command was sent from, before the night falls on it (docs/decisions/counter.md, "Every visit ends with the visitor
// going"). The server has already moved on, so that room is only looked at: its one way on is the slip's "Go on".
import type { PlaceView } from '../../api';
import type { Counter } from '../facts';
import type { Talk } from '../talk/talk';

/** What is read in the old room: the marked lines, and after them the slot play lands in. */
export function leavingTalk(place: PlaceView): Talk {
  return { items: place.said.filter((s) => s.in_ended_slot), goesOn: true };
}

/** Whether `place` still has a marked line to read in the room `drawn`. That room is the one they were said in only while
 * it is one command behind: a save moved on elsewhere may have left it further back. */
export function seesOut(drawn: Counter | null, place: PlaceView): drawn is Counter {
  return drawn !== null && place.after === drawn.commands + 1 && place.index < leavingTalk(place).items.length;
}

/** Stands down every control of the old room but the slip's and Menu, out of reach of a tap, the keyboard and a reader. */
export function standStill(room: HTMLElement): void {
  for (const button of room.querySelectorAll<HTMLElement>('button')) {
    if (button.dataset['action'] === 'menu' || button.closest('.slip') !== null) continue;
    button.setAttribute('aria-disabled', 'true');
    button.setAttribute('inert', '');
    button.classList.remove('target');
  }
}
