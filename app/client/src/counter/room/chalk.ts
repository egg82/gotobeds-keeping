// The church door across the way, seen at the window's edge: the sexton's last readings of the water, chalked one under
// another as moved or still, the newest at the foot. The server decides whether each stuck; the page only writes it. No
// owned sprite is a church door, so the door is the planks tile with the words set in the pixel font.
import type { ChalkView } from '../../api';
import { sprite } from '../art';
import { el } from '../dom';

/** What the door says of the week: "moved", or "still 2 Saturdays" while the mark has stood still (never "still 0"). */
function weekText(chalk: ChalkView): string {
  const weeks = chalk.weeks_stuck;
  return weeks === 0 ? 'moved' : `still ${weeks} ${weeks === 1 ? 'Saturday' : 'Saturdays'}`;
}

/** What a screen reader hears for the door; the day strip's line without the next visit. */
export function chalkLabel(chalk: ChalkView): string {
  return `Water mark: ${weekText(chalk)}`;
}

/** The day strip's line on a narrow screen, where the door is too small to read, and the room line: how the week reads, and
 * the next visit when one is known ("Thu: notice", room/assessor.ts). "Water mark: still 2 Saturdays · Thu: notice". */
export function waterText(chalk: ChalkView, nextVisit: string | null = null): string | null {
  if (chalk.readings.length === 0) return null;
  return `${chalkLabel(chalk)}${nextVisit === null ? '' : ` · ${nextVisit}`}`;
}

/** The door's chalk, a word a week, oldest first. */
export function doorMarks(chalk: ChalkView): string[] {
  return chalk.readings.map((r) => (r.stuck ? 'still' : 'moved'));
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

const CROWD_FIGURES = 5;

export function drawDoor(doc: Document, chalk: ChalkView): HTMLElement {
  const door = el(doc, 'span', 'church-door');
  for (const mark of doorMarks(chalk)) door.append(el(doc, 'span', 'mark', mark));
  door.setAttribute('role', 'img');
  door.setAttribute('aria-label', chalkLabel(chalk));
  return door;
}
