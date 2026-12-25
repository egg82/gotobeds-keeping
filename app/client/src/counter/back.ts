// The counter's side of the back room laid over it: the counter is kept on the room's newest state, so the next command
// follows on from the room's, and it is drawn again when the player walks back, or when a room's command answers after that.
import { getPlace, type Outcome, type PlaceView, type StateView } from '../api';
import type { Links } from '../backroom/state';
import { counterFrom, type Counter } from './facts';
import type { Send } from './talk/choices';
import { placeAt } from './talk/place';
import { settle } from './talk/play';

/** What the back room's links reach of the counter beneath. */
export interface Home {
  counter(): Counter | null;
  take(counter: Counter): void;
  /** The log length the reading belongs to. */
  after(): number;
  read(place: PlaceView): void;
  say(message: string | null): void;
  redraw(): void;
  refocus(): void;
  /** The focus is in the counter's room. */
  focused(): boolean;
  /** A command of the counter's own is on its way. */
  sending(): boolean;
  send: Send;
}

/** Back from the back room, whose commands the counter did not draw: the reading as the server now keeps it. */
async function reread(home: Home): Promise<void> {
  const counter = home.counter();
  if (counter === null) return;
  home.say(null);
  const found = await getPlace(counter.saveId);
  // A command played while the place was on its way has moved the reading on, past what this read was for.
  if (home.after() <= counter.commands) home.read(placeAt(counter.commands, found));
  home.redraw();
  home.refocus();
}

/** What a room's command came to once its player had walked out: drawn or said on the counter. With a command of the
 * counter's own on its way, that one's answer draws the newer state. */
async function late(home: Home, outcome: Outcome): Promise<void> {
  const counter = home.counter();
  if (counter === null || home.sending() || outcome.kind === 'stale') return;
  const step = await settle(counter, outcome);
  if (step.kind === 'moved') home.take(step.counter);
  else if (step.message !== null) home.say(step.message);
  else return;
  const focused = home.focused();
  home.redraw();
  if (focused) home.refocus();
}

export function linksFor(home: Home): Links {
  return {
    sync: (state: StateView) => home.take(counterFrom(state)),
    send: home.send,
    back: () => void reread(home),
    late: (outcome) => void late(home, outcome),
  };
}
