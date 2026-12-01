// Going in: the door swings through the pack's four frames and warm light comes out, while the save is found or made;
// then the counter loads. With motion off the door is simply open. The frames are drawing only: the save decides.
import { currentPrefs } from '../shell/prefs';
import type { Result, Why } from './calls';

export interface Entry {
  /** The door strip's frame, 0 shut to 3 open. */
  frame: number;
  /** The doorway has opened and the lane is fading to the inside. */
  inside: boolean;
  cancel(): void;
}

const FRAME_MS = 130;
const INSIDE_MS = 450;

export function door(redraw: () => void, made: Promise<Result<{ save_id: number }>>, enter: (saveId: number) => void,
  failed: (why: Why) => void): Entry {
  const still = currentPrefs().motion === 'off';
  const timers: number[] = [];
  let live = true;
  const entry: Entry = {
    frame: still ? 3 : 0,
    inside: still,
    cancel: () => {
      live = false;
      timers.forEach((t) => window.clearTimeout(t));
    },
  };
  const swung = new Promise<void>((resolve) => {
    if (still) return resolve();
    for (let f = 1; f <= 3; f++) {
      timers.push(window.setTimeout(() => {
        entry.frame = f;
        redraw();
      }, f * FRAME_MS));
    }
    timers.push(window.setTimeout(() => {
      entry.inside = true;
      redraw();
    }, 3 * FRAME_MS + FRAME_MS));
    timers.push(window.setTimeout(resolve, 3 * FRAME_MS + FRAME_MS + INSIDE_MS));
  });
  void made.then(async (answer) => {
    if (!answer.ok) {
      entry.cancel();
      return failed(answer.why);
    }
    await swung;
    if (live) enter(answer.value.save_id);
  });
  return entry;
}
