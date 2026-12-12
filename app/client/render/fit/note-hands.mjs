// A real-browser check that a wall note offering two hand buttons (Set one aside and Let it go, say) draws each in its own
// place: no two of the note's hand buttons overlap, at a phone's width and a desktop's.
// The page is the built bundle with its API stubbed from a captured fixture, so it needs no server and no bought art.
// Usage: npm run build && node render/fit/note-hands.mjs
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

const SCREEN = SCREENS.find((s) => s.name === 'wall note, two hands');
const SIZES = [[260, 563], [390, 844], [1280, 900]];
// The old rule put back: every hand button in the one cell at the note's right.
const ONE_CELL = '.note > .hand { grid-column: 2 !important; grid-row: 1 / span 3 !important; }';

/** The hand buttons of the first note and which pairs of them share any area. */
function measure() {
  const hands = [...document.querySelectorAll('.ledger .note > .hand')].map((e) => [e.getAttribute('data-action'), e.getBoundingClientRect()]);
  const over = [];
  for (let i = 0; i < hands.length; i++) for (let j = i + 1; j < hands.length; j++) {
    const [a, b] = [hands[i][1], hands[j][1]];
    if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) over.push(`${hands[i][0]} and ${hands[j][0]}`);
  }
  return { count: hands.length, over };
}

async function problems(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, SCREEN);
  await reach(page, SCREEN);
  if (plant) await page.addStyleTag({ content: plant });
  await page.waitForTimeout(50);
  const got = await page.evaluate(measure);
  await page.close();
  if (got.count < 2) return [`the note has ${got.count} hand buttons, not two`];
  return got.over.map((pair) => `${pair} overlap`);
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await problems(browser, size);
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
}
const caught = await problems(browser, SIZES[0], ONE_CELL);
console.log(`${SIZES[0][0]} wide, plant "one cell": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
if (caught.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
