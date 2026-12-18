// Introducing the shop (docs/decisions/teaching.md, "Every mechanic is pointed at once, the first time it is needed"):
// the API says which step is now and which bar controls are still greyed; this draws them and routes their taps. A
// greyed control keeps its place, its name (with "not yet introduced" added) and its focus, and never blocks: tapping
// it sends its `introduce`, says its line and then does what it always does. The step's own control is lit the same
// way.
import './intro.css';
import type { IntroductionView, IntroductionsView } from '../api';
import type { Counter } from '../counter/facts';
import type { Item } from '../counter/talk/talk';
import { el } from '../counter/dom';
import { actionButton, labelOf, region, type ActionId, type Fill } from '../actions/vocabulary';

/** Sends `introduce` for a step, shows `line` if given (a greyed control tapped early), then runs `then`, whatever the
 * answer: an introduction never stands between the player and the control. */
export type Introducer = (intro: string, line: string | null, then: () => void) => void;

export type Tap = (control: HTMLElement) => void;

/** Added to a greyed control's accessible name. */
export const NOT_YET = 'not yet introduced';

/** What a step points at that is not an action: the notes on the counter's wall. */
export const WALL = 'wall';

/** The bar's End while the slot is done: the step about the slot passing lights it. Its own target, not `end_slot`, since
 * the engine counts an end from a done slot as that step used and any other end as End's own (`counter/introduce.py`). */
export const END_DONE = 'end_done_slot';

/** The step now, if it points at `target`. */
export function stepAt(intros: IntroductionsView | null, target: string): IntroductionView | null {
  const step = intros?.step ?? null;
  return step !== null && step.points_at === target ? step : null;
}

export function greyedAt(intros: IntroductionsView | null, action: ActionId): IntroductionView | null {
  return intros?.greyed.find((g) => g.points_at === action) ?? null;
}

/** `act` for the control `action`, introducing it first when it is greyed or the step lights it. Inert stays inert. */
export function viaIntro(intros: IntroductionsView | null, action: ActionId, act: Tap | null, introduce: Introducer): Tap | null {
  if (act === null) return null;
  const step = stepAt(intros, action);
  const grey = greyedAt(intros, action);
  const intro = step ?? grey;
  if (intro === null) return act;
  return (control) => introduce(intro.id, step === null ? intro.line : null, () => act(control));
}

/** Marks `button` for `action`: greyed (dimmed, its name saying so, still focusable) or lit as the step's control. */
export function mark<T extends HTMLElement>(button: T, intros: IntroductionsView | null, action: ActionId): T {
  if (stepAt(intros, action) !== null) button.classList.add('target');
  const grey = greyedAt(intros, action);
  if (grey !== null) {
    button.classList.add('greyed');
    button.dataset['greyed'] = grey.id;
    const fill = button.dataset['fill'] === undefined ? {} : (JSON.parse(button.dataset['fill']) as Fill);
    button.setAttribute('aria-label', `${labelOf(action, fill)}, ${NOT_YET}`);
  }
  return button;
}

/** The step's line and its "Go on", at the top of the choices row; a status, so a screen reader hears it. "Go on" passes
 * the pointer and nothing else: the control it points at is ungreyed, and the other steps are as they were. The step
 * that points at End on a done slot has none of its own, since End is the way past it (`continues` false). */
export function stepBox(doc: Document, step: IntroductionView, introduce: Introducer, continues = true): HTMLElement {
  const line = el(doc, 'p', 'intro-line', step.line);
  line.setAttribute('role', 'status');
  const box = el(doc, 'div', 'intro-step', line);
  if (continues) box.append(region(el(doc, 'div', 'foot', actionButton(doc, 'go_on', {}, 'obj choice quiet', () => introduce(step.id, null, () => undefined))), 'foot'));
  return box;
}

/** The step now, if what it points at is one of `targets` (the controls the screen draws); else null, and the screen
 * shows nothing of it. */
export function stepOn(intros: IntroductionsView | null, targets: readonly string[]): IntroductionView | null {
  const step = intros?.step ?? null;
  return step !== null && targets.includes(step.points_at) ? step : null;
}

/** A quiet moment on screen: nobody at the counter, and nothing on the slip but the slot's closing line (or nothing at
 * all), so no beat's person is there. A step is drawn, and lights its control, only then. */
export function quietNow(counter: Counter | null, item: Item | undefined): boolean {
  return counter !== null && counter.visit === null && (item === undefined || item.line.id === counter.closing?.id);
}
