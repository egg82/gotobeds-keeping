// A greyed "Tie off" says why (#647): an unguided ring that frees the subject or leaves it unheld greys the control and
// shows one line under the foot; a ring that holds fast leaves it live with no line; the guided First is as it was.
// SHOTS=<dir> saves the two lines at 1280 and 390. Usage: npm run build && node render/tie-off-line.mjs
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS } from './screens.mjs';
import { reach, settle, stub } from './stage.mjs';

const screen = SCREENS.find((s) => s.name === 'threading');
const unguided = { ...ROUTES['/api/threadings/'], guide: [] };
const RINGS = [
  ['freed', ['tooth', 'bit', 'grass', 'feather'], "As it's threaded, this ring frees Kit. Tie off once it holds fast.", true],
  ['unheld', ['tooth', 'grass', 'bit', 'feather'], "As it's threaded, nothing holds Kit. Tie off once it holds fast.", true],
  ['fast', ['tooth', 'bit', 'feather', 'grass'], null, false],
];
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };

async function open(width, height, guided) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, screen);
  if (!guided) await page.route('**/api/threadings/**', (route) => route.fulfill({ json: unguided }));
  await reach(page, screen);
  return page;
}

for (const [width, height] of [[1280, 800], [390, 844]]) {
  for (const [name, ring, want, greyed] of RINGS) {
    const page = await open(width, height, false);
    for (const [at, charm] of ring.entries()) {
      await page.click(`[data-key="charm-${charm}"]`);
      await page.click(`[data-key="place-${at}"]`);
    }
    await settle(page);
    const got = await page.evaluate(() => ({
      line: document.querySelector('.th-foot .missing')?.textContent ?? null,
      greyed: document.querySelector('[data-action="tie_off"]')?.getAttribute('aria-disabled') === 'true',
    }));
    check(`${width}px ${name} ring: line ${JSON.stringify(got.line)}, Tie off ${got.greyed ? 'greyed' : 'live'}`, got.line === want && got.greyed === greyed);
    if (want !== null && process.env.SHOTS !== undefined) {
      mkdirSync(process.env.SHOTS, { recursive: true });
      await page.screenshot({ path: `${process.env.SHOTS}/tie-off-${name}-${width}.png` });
    }
    await page.close();
  }
}
// The guided First is as it was: no line, and its commit step is live.
const guided = await open(1280, 800, true);
const lit = await guided.evaluate(() => document.querySelector('.th-foot .missing') === null);
check(`guided First: no line (${lit})`, lit);
await browser.close();
for (const l of lines) console.log(l);
process.exit(ok ? 0 : 1);
