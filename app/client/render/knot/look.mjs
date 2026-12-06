// A daylight knot is drawn as a thread with tied knots, in the case's own thread colour, and shows none of the night
// keeping's white circle, round sockets or amber stretches; the keeping beside it still does. SHOTS=<dir> saves the
// frames. Usage: npm run build && node render/knot/look.mjs
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const screen = SCREENS.find((s) => s.name === 'threading');
const kit = { ...ROUTES['/api/threadings/'], guide: [] };
const TABLES = { knot: { ...kit, everyday: true, thread: '#524d46' }, keeping: kit };
const RING = ['tooth', 'bit', 'feather', 'grass'];
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };

async function frame(name, width, height, tie) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, screen);
  await page.route('**/api/threadings/**', (route) => route.fulfill({ json: TABLES[name] }));
  await reach(page, screen);
  if (tie) {
    for (const [at, charm] of RING.entries()) {
      await page.click(`[data-key="charm-${charm}"]`);
      await page.click(`[data-key="place-${at}"]`);
    }
  }
  await settle(page);
  const got = await page.evaluate(() => ({
    thread: getComputedStyle(document.querySelector('.th-ring .thread') ?? document.body).stroke,
    cord: document.querySelectorAll('.th-ring .cord-art').length,
    sockets: document.querySelectorAll('.th-ring .sk').length,
    bare: document.querySelectorAll('.th-ring .knot-bare').length,
    held: document.querySelectorAll('.th-ring .knot-held').length,
    spans: (document.querySelector('.th-ring .thread')?.getAttribute('d') ?? '').split(/(?=[MQ])/).map((c) => c[0]).join(''),
    amber: [...document.querySelectorAll('.th-ring svg *')].filter((n) => /232, 168, 78/.test(getComputedStyle(n).stroke)).length,
  }));
  if (process.env.SHOTS !== undefined) {
    mkdirSync(process.env.SHOTS, { recursive: true });
    await page.screenshot({ path: `${process.env.SHOTS}/knot-look-${name}-${tie ? 'tied' : 'cold'}-${width}.png` });
  }
  await page.close();
  return got;
}

for (const [width, height] of [[1280, 800], [390, 844]]) {
  const cold = await frame('knot', width, height, false);
  check(`${width}px cold knot: thread in the case's colour, four bare places (${JSON.stringify(cold)})`,
    cold.thread === 'rgb(82, 77, 70)' && cold.bare === 4 && cold.held === 0 && cold.cord === 0 && cold.sockets === 0 && cold.amber === 0 && cold.spans === 'MQQQQ');
  const tied = await frame('knot', width, height, true);
  check(`${width}px tied knot: four knots held, no cord circle, no amber (${JSON.stringify(tied)})`,
    tied.held === 4 && tied.bare === 0 && tied.cord === 0 && tied.sockets === 0 && tied.amber === 0);
  const keeping = await frame('keeping', width, height, true);
  check(`${width}px night keeping: the cut cord and round sockets (${JSON.stringify(keeping)})`, keeping.cord > 1 && keeping.sockets === 4 && keeping.held === 0);
}
await browser.close();
for (const l of lines) console.log(l);
process.exit(ok ? 0 : 1);
