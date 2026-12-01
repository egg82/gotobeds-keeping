// What the shop says when a command does not go through. Keyed on the API's error code; a code the page does not know
// is never shown raw.
const LINES: Record<string, string> = {
  slot_closed: 'The shop is shut. There are no hours to spend.',
  not_enough_hours: "There aren't enough hours left for that.",
  not_here: "They've gone from the counter.",
  nothing_here: 'No one is at the counter.',
};

export const STALE_LINE = 'The counter had moved on.';
export const DOWN_LINE = 'The shop is closed for now.';

export function refusalLine(code: string): string {
  return LINES[code] ?? "That can't be done now.";
}
