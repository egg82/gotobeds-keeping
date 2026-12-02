// The church door across the way, seen at the window's edge: the sexton's last readings of the water, chalked one under
// another, the newest at the foot. The server decides each number and whether it stuck; the page only writes them. No
// owned sprite is a church door, so the door is the planks tile with the numbers set in the pixel font.
import type { ChalkView } from '../../api';
import { el } from '../dom';

/** 58 inches as the post reads it: "4′10″". */
export function feetText(inches: number): string {
  const sign = inches < 0 ? '-' : '';
  const n = Math.abs(inches);
  return `${sign}${Math.floor(n / 12)}′${n % 12}″`;
}

/** What a screen reader hears for the door: the numbers in order, and how long the newest has stood. */
export function chalkLabel(chalk: ChalkView): string {
  const read = chalk.readings.map((r) => feetText(r.inches)).join(', ');
  const stood = chalk.weeks_stuck === 0 ? '' : `; the last ${chalk.weeks_stuck === 1 ? 'reading' : `${chalk.weeks_stuck} readings`} did not move`;
  return `The church door, chalked ${read}${stood}`;
}

/** The day strip's line on a narrow screen, where the door is too small to read: the newest reading, and how long it
 * has stuck while it has, and the next visit when one is known ("Thu: notice", room/assessor.ts). "Water mark 4′11″ ·
 * stuck 2 weeks · Thu: notice"; never "stuck 0 weeks". */
export function waterText(chalk: ChalkView, nextVisit: string | null = null): string | null {
  const newest = chalk.readings[chalk.readings.length - 1];
  if (newest === undefined) return null;
  const weeks = chalk.weeks_stuck;
  const stuck = weeks === 0 ? '' : ` · stuck ${weeks} ${weeks === 1 ? 'week' : 'weeks'}`;
  return `Water mark ${feetText(newest.inches)}${stuck}${nextVisit === null ? '' : ` · ${nextVisit}`}`;
}

export function drawDoor(doc: Document, chalk: ChalkView): HTMLElement {
  const door = el(doc, 'span', 'church-door');
  for (const reading of chalk.readings) {
    door.append(el(doc, 'span', 'mark', feetText(reading.inches)));
  }
  door.setAttribute('role', 'img');
  door.setAttribute('aria-label', chalkLabel(chalk));
  return door;
}
