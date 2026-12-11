// The clips the 260x563 phone case found on its first run (#918), held by name so a new clip still fails. The list only
// shrinks: a clip that grows past `by` fails, and a held clip that is no longer found fails until its entry is removed.
// Each entry is an issue to fix, never a place to park a new clip.

/** [view, screen, the clip's name as render/fit/fit-check.mjs words it before " by Npx", the most px it may stick out, issue]. */
export const HELD = [
  ['phone zoom 150', 'resting, the fullest stock', 'span out of nav.shelf.region', 3, 919],
];

/** `found` (the check's lines for `screen` at `view`) with the held clips taken out, and a line for each held clip that is gone. */
export function afterHeld(found, view, screen) {
  const mine = HELD.filter(([v, s]) => v === view && s === screen);
  const seen = new Set();
  const rest = found.filter((line) => !mine.some(([, , clip, by], i) => {
    if (!line.startsWith(`${clip} by `) || Number.parseInt(line.slice(clip.length + 4), 10) > by) return false;
    seen.add(i);
    return true;
  }));
  const gone = mine.filter((_, i) => !seen.has(i)).map(([, , clip, , issue]) => `held clip "${clip}" (#${issue}) is gone: remove it from render/fit/held.mjs`);
  return [...rest, ...gone];
}
