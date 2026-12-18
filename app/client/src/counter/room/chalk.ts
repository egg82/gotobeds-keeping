// The church door across the way, seen at the window's edge: the sexton's last readings of the water, chalked one under
// another as a chalk stroke, long if it moved and short if it stuck, the newest at the foot. The server decides whether each stuck; the
// page only draws it, and the words stay in the label. No owned sprite is a church door, so the door is an arched
// stone-grey outline with code-drawn strokes, as the cords are.
import type { ChalkView } from '../../api';
import { sprite } from '../art';
import { el } from '../dom';

/** What the door says of the past weeks: "moved last time", "stuck last time", or "stuck 3 Saturdays running" (never "0 Saturdays"). */
function weekText(weeks: number): string {
  if (weeks === 0) return 'moved last time';
  return weeks === 1 ? 'stuck last time' : `stuck ${weeks} Saturdays running`;
}

/** What a screen reader hears for the door; the day strip's line without the next visit. Until the shop has seen a reading
 * of its own (`seen`) the door is only named: there is no last time to report. */
export function chalkLabel(chalk: ChalkView): string {
  if (!chalk.seen) return 'The church door';
  return `Water mark: ${weekText(chalk.weeks_stuck)}`;
}

/** The day strip's line on a narrow screen, where the door is too small to read, and the room line: how the week reads, and
 * the next visit when one is known ("Thu: notice", room/assessor.ts). "Water mark: stuck 2 Saturdays running · Thu: notice".
 * Nothing until the server says the shop has seen a reading of its own (`seen`): before that there is no last time. */
export function waterText(chalk: ChalkView, nextVisit: string | null = null): string | null {
  if (!chalk.seen || chalk.readings.length === 0) return null;
  return `${chalkLabel(chalk)}${nextVisit === null ? '' : ` · ${nextVisit}`}`;
}

/** How long each of the door's strokes is, oldest first: a reading that moved is `long`, one that stuck is `short`, so a run
 * of still Saturdays reads as a column of stubs. */
export function strokeLengths(chalk: ChalkView): ('long' | 'short')[] {
  return chalk.readings.map((r) => (r.stuck ? 'short' : 'long'));
}

/** The villagers at the door, one per entry the server names, in the order it names them: `waiting` ones face the door,
 * `passing` ones are going by it with their backs to it. `--i` is the figure's place in the knot. */
export function drawCrowd(doc: Document, chalk: ChalkView): HTMLElement[] {
  return chalk.crowd.map((who, i) => {
    const face = who === 'waiting' ? 'up' : 'left';
    const figure = sprite(doc, 'scenery', `crowd${i % CROWD_FIGURES}_${face}`, `crowd ${who}`, 'calc(var(--wu) * .05)');
    figure.style.setProperty('--i', String(i));
    return figure;
  });
}

export const CROWD_FIGURES = 5;

export function drawDoor(doc: Document, chalk: ChalkView): HTMLElement {
  const door = el(doc, 'span', 'church-door');
  for (const length of strokeLengths(chalk)) door.append(el(doc, 'span', 'row', el(doc, 'span', `stroke ${length}`)));
  door.setAttribute('role', 'img');
  door.setAttribute('aria-label', chalkLabel(chalk));
  return door;
}
