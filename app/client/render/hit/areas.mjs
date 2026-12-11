// A real-browser check that the smoke board's controls (a herb's Light or Loose end and Wet, and the knot on each thread) can
// be hit with a 44 px square on a phone, though the drawn controls are smaller: the box a tap reaches is found by probing
// outward from each control's centre. Run against the page with the hit boxes removed, which the check must catch.
// LIST=1 lists every control of every back-room board narrower or shorter than 44 px at 390, for a survey.
// Usage: npm run build && node render/hit/areas.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { chromium } from 'playwright-core';
import { readFileSync } from 'node:fs';
import { ROUTES, SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const MIN = 44;
const WIDTH = 390;
const bells = JSON.parse(readFileSync('test/forgetting/fixtures/bells_sickroom.json', 'utf8'));
const BOARDS = [
  { name: 'forgetting', screen: 'forgetting', route: '/api/forgettings/', table: ROUTES['/api/forgettings/'], smoke: true },
  { name: 'forgetting, by day', screen: 'forgetting', route: '/api/forgettings/', table: bells, smoke: true },
  { name: 'threading, by day', screen: 'threading', route: '/api/threadings/', table: { ...ROUTES['/api/threadings/'], everyday: true, thread: '#524d46' } },
  { name: 'threading', screen: 'threading', route: '/api/threadings/', table: ROUTES['/api/threadings/'] },
  { name: 'bottle', screen: 'bottle', route: '/api/callings/', table: ROUTES['/api/callings/'] },
  { name: 'unthreading', screen: 'unthreading', route: '/api/saves/1/unthreadings/', table: ROUTES['/api/saves/1/unthreadings/'] },
  { name: 'back room', screen: 'back room, a slack ring', route: null, table: null },
];
const SMOKE = '.fg-knot, .fg-do';
const PLANT = '.th :is(.fg-knot, .fg-do)::after { display: none !important; }';

/** In the page: for every control matching `sel`, the width and height a tap reaches around its centre (probed outward). */
function reach44(sel) {
  const out = [];
  for (const el of document.querySelectorAll(sel)) {
    el.scrollIntoView({ block: 'center', inline: 'center' });
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const [cx, cy] = [r.left + r.width / 2, r.top + r.height / 2];
    const owns = (x, y) => { const t = document.elementFromPoint(x, y); return t !== null && el.contains(t); };
    const run = (dx, dy) => { let n = 0; while (n < 80 && owns(cx + dx * (n + 1), cy + dy * (n + 1))) n++; return n; };
    out.push({ name: `${el.className.toString().replace(/\s+/g, '.')} "${(el.getAttribute('aria-label') || el.textContent).trim().slice(0, 24)}"`,
      w: Math.round(run(-1, 0) + run(1, 0) + 1), h: Math.round(run(0, -1) + run(0, 1) + 1), drawn: `${Math.round(r.width)}x${Math.round(r.height)}` });
  }
  return out;
}

async function measure(browser, board, sel, plant) {
  const page = await browser.newPage({ viewport: { width: WIDTH, height: 844 } });
  const screen = SCREENS.find((s) => s.name === board.screen);
  await stub(page, screen);
  if (board.route !== null) await page.route(`**${board.route}**`, (route) => route.fulfill({ json: { ...board.table, guide: [] } }));
  await reach(page, screen);
  if (plant) await page.addStyleTag({ content: plant });
  await settle(page);
  const got = await page.evaluate(reach44, sel);
  await page.close();
  return got;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
if (process.env.LIST) {
  for (const board of BOARDS) {
    const seen = new Set();
    const all = await measure(browser, board, 'button, [role="button"], [data-control]', null);
    console.log(`${board.name}: ${all.length} controls probed`);
    for (const c of all) {
      if ((c.w >= MIN && c.h >= MIN) || seen.has(c.name)) continue;
      seen.add(c.name);
      console.log(`${board.name}: ${c.name} drawn ${c.drawn}, hit ${c.w}x${c.h}`);
    }
  }
} else {
  for (const board of BOARDS.filter((b) => b.smoke)) {
    const got = await measure(browser, board, SMOKE, null);
    const small = got.filter((c) => c.w < MIN || c.h < MIN);
    console.log(`${board.name}: ${got.length} controls, ${got.length === 0 ? 'NONE FOUND' : small.length === 0 ? `all reach 44x44 (drawn ${[...new Set(got.map((c) => c.drawn))].join(', ')})` : small.map((c) => `${c.name} hit ${c.w}x${c.h}`).join('; ')}`);
    if (got.length === 0 || small.length > 0) failed = true;
  }
  // A planted case, stopped at its first catch: the hit boxes taken away leave the drawn controls their own size.
  const planted = await measure(browser, BOARDS[0], SMOKE, `${PLANT}`);
  const caught = planted.some((c) => c.w < MIN || c.h < MIN);
  console.log(`plant "no hit boxes": ${caught ? 'caught' : 'MISSED'}`);
  if (!caught) failed = true;
}
await browser.close();
process.exit(failed ? 1 : 0);
