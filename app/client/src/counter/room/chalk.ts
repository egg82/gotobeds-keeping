// The church door across the way, seen at the window's edge: the sexton's last readings of the water, chalked one under
// another as a chalk stroke at the reading's height, the newest at the foot. The server decides whether each stuck; the
// page only draws it, and the words stay in the label. No owned sprite is a church door, so the door is the planks tile
// with code-drawn strokes, as the cords are.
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

/** Where each of the door's readings sits in its row, 0 at the foot to 1 at the top, oldest first: the readings' inches
 * spread over the span of these four, so a still reading repeats the height before it and a door that never moved sits mid-row. */
export function strokeHeights(chalk: ChalkView): number[] {
  const inches = chalk.readings.map((r) => r.inches);
  const low = Math.min(...inches);
  const span = Math.max(...inches) - low;
  return inches.map((n) => (span === 0 ? 0.5 : (n - low) / span));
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
  for (const height of strokeHeights(chalk)) {
    const row = el(doc, 'span', 'row');
    const stroke = el(doc, 'span', 'stroke');
    stroke.style.setProperty('--h', height.toFixed(2));
    row.append(stroke);
    door.append(row);
  }
  door.setAttribute('role', 'img');
  door.setAttribute('aria-label', chalkLabel(chalk));
  return door;
}
