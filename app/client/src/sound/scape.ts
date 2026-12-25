// Wires the mixer to the page: the stack's hearing (the place and the day's weather), the Settings prefs, the first
// gesture (browsers keep audio locked until one) and the tab being hidden. Sound is presentation only: nothing here
// reads or sends game state, and nothing waits on it.
import { currentPrefs, PREFS_EVENT, type Prefs } from '../shell/prefs';
import type { Hearing, StateStack } from '../shell/stack';
import { fetchBytes, Mixer, type FetchBytes, type Later } from './engine';
import { CUE_EVENT } from './cue';
import { crossing, CUE_SHOTS, FADE_S, fadeFor, levels, THRESHOLD, volumes } from './mix';

export interface SoundPorts {
  context(): AudioContext;
  fetcher: FetchBytes;
  prefs(): Prefs;
  later?: Later;
}

const BROWSER: SoundPorts = { context: () => new AudioContext(), fetcher: fetchBytes, prefs: currentPrefs };

export function startSound(doc: Document, stack: StateStack, ports: SoundPorts = BROWSER): void {
  let ctx: AudioContext | null = null;
  let mixer: Mixer | null = null;
  let hearing: Hearing = stack.hearing();
  let prefs = ports.prefs();

  /** Nobody can hear it: sound off, the overall volume at 0, or a hidden tab. */
  const silent = (): boolean => prefs.sound === 'off' || prefs.volume === 0 || doc.hidden;

  const apply = (fade = FADE_S): void => {
    if (ctx === null || mixer === null) return;
    if (silent()) {
      void ctx.suspend();
      return;
    }
    void ctx.resume();
    const { overall, kinds } = volumes(prefs);
    mixer.volume(overall, kinds);
    mixer.set(levels(hearing), fade);
  };

  // Called inside a gesture's handler, the only place a browser lets an AudioContext start.
  const unlock = (): void => {
    if (mixer !== null || prefs.sound === 'off') return;
    ctx = ports.context();
    mixer = new Mixer(ctx, ports.fetcher, ports.later);
    apply();
  };

  doc.addEventListener('pointerdown', unlock, { capture: true });
  doc.addEventListener('keydown', unlock, { capture: true });
  doc.addEventListener(PREFS_EVENT, () => {
    prefs = ports.prefs();
    unlock(); // turning sound on in Settings is itself a gesture
    apply();
  });
  // No prompt and no autoplay: sound is on by default and simply begins with the player's first tap or key.
  doc.addEventListener('visibilitychange', () => apply());
  doc.addEventListener(CUE_EVENT, (event) => {
    const shot = CUE_SHOTS[(event as CustomEvent<string>).detail];
    if (shot !== undefined && mixer !== null && !silent()) void mixer.play(shot.sound, shot.db);
  });
  stack.onHearing((next) => {
    const shot = crossing(hearing.place, next.place);
    const fade = fadeFor(hearing.place);
    hearing = next;
    apply(fade);
    if (shot !== null && mixer !== null && !silent()) void mixer.play(shot, THRESHOLD.db);
  });
}
