// The counter's side of the back room laid over it: the counter is kept on the room's newest state, so the next command
// follows on from the room's, and it is drawn again when the player walks back.
import { getPlace, type PlaceView, type StateView } from '../api';
import type { Links } from '../backroom/state';
import { counterFrom, type Counter } from './facts';
import type { Send } from './talk/choices';
import { placeAt } from './talk/place';

/** What the back room's links reach of the counter beneath. */
export interface Home {
  counter(): Counter | null;
  take(counter: Counter): void;
  read(place: PlaceView): void;
  say(message: string | null): void;
  redraw(): void;
  refocus(): void;
  send: Send;
}

/** Back from the back room, whose commands the counter did not draw: the reading as the server now keeps it. */
async function reread(home: Home): Promise<void> {
  const counter = home.counter();
  if (counter === null) return;
  home.read(placeAt(counter.commands, await getPlace(counter.saveId)));
  home.say(null);
  home.redraw();
  home.refocus();
}

export function linksFor(home: Home): Links {
  return {
    sync: (state: StateView) => home.take(counterFrom(state)),
    send: home.send,
    back: () => void reread(home),
  };
}
