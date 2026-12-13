// A real-browser check of the bottom bar on a phone: at 260 wide (a 390-wide phone at 150% browser zoom) and at 390, every
// label's text sits inside its own button and no two labels overlap or touch, with the night's End label at its longest
// ("End night · to Sat 6 Jun, night"). The page is the built bundle with its API stubbed from a captured state, so it needs
// no server and no bought art.
// Usage: npm run build && node render/fit/bar-labels.mjs
import { chromium } from 'playwright-core';
import { reach, stub } from '../stage.mjs';
import { startState } from '../screens.mjs';

const SCREEN = { name: 'the night with its landing named', state: 'counter/fixtures/settled/slot_done', steps: [] };
const SIZES = [[260, 563, 1.5], [390, 844, 1]];
const GAP = 2; // CSS px the least that keeps one label's letters off the next's
// The bar as it was: equal floors of zero width, the old padding and size of type, the shorter bar.
const OLD_BAR = '.shelf { padding: 0 calc(var(--u) * 2px) !important; gap: calc(var(--u) * 1px) !important; } .shelf .obj { min-width: 0 !important; font-size: calc(.66em / var(--ts, 1)) !important; }'
  + ' .counter { grid-template-rows: auto auto minmax(min-content, 1fr) calc(var(--u) * 23px) !important; }';

/** The state: the slot is night and ending it lands on Saturday 6 June, night. */
function state() {
  const s = startState(SCREEN);
  const day = { ...s.end_lands.day, day: 125, month: 6, day_of_month: 6, weekday: 'saturday', feast: null };
  return { ...s, slot: 'night', end_lands: { slot: 'night', day, past_next: true } };
}

/** The reasons a bar label is hard to read: text outside its button, or within `gap` of another button's text. */
function measure(gap) {
  const lines = [...document.querySelectorAll('.shelf .obj')].map((b) => {
    const range = document.createRange();
    range.selectNodeContents(b);
    return { name: b.textContent.trim(), button: b.getBoundingClientRect(), rects: [...range.getClientRects()].filter((r) => r.width > 1 && r.height > 1) };
  });
  const problems = [];
  if (lines.length < 6) problems.push(`${lines.length} bar buttons, not 6 or more`);
  for (const l of lines) {
    for (const r of l.rects) {
      if (r.left < l.button.left - 0.5 || r.right > l.button.right + 0.5 || r.top < l.button.top - 0.5 || r.bottom > l.button.bottom + 0.5) {
        problems.push(`"${l.name}" runs out of its button`);
        break;
      }
    }
  }
  for (let i = 0; i < lines.length; i++) {
    for (let j = i + 1; j < lines.length; j++) {
      const near = lines[i].rects.some((a) => lines[j].rects.some((b) => a.left < b.right + gap && b.left < a.right + gap && a.top < b.bottom && b.top < a.bottom));
      if (near) problems.push(`"${lines[i].name}" and "${lines[j].name}" touch`);
    }
  }
  return { problems, cw: document.documentElement.clientWidth };
}

async function barAt(browser, [width, height, dpr], plant) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: dpr });
  await stub(page, SCREEN);
  await page.route('**/api/saves/1/state', (route) => route.fulfill({ json: state() }));
  await reach(page, SCREEN);
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  const got = await page.evaluate(measure, GAP);
  await page.close();
  if (got.cw !== width) got.problems.push(`laid out at ${got.cw}, not ${width}`);
  return got.problems;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await barAt(browser, size);
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
}
const caught = await barAt(browser, SIZES[0], OLD_BAR);
console.log(`${SIZES[0][0]} wide, plant "the bar as it was": ${caught.length > 0 ? `caught (${caught[0]})` : 'MISSED'}`);
if (caught.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
