// A reload on a screen that covers Menu comes back to the same screen as it was drawn (#546): every sheet, the back room
// and what lies over it, each working's surface and the opening's lines. Each case is reached by its taps, then changed
// the way a player leaves it (a page turned, jars swapped and one lifted, a plan pencilled and a charm in hand, a line
// read on), and must draw differently for that change; what is drawn is read, the page is reloaded and entered again by
// the door, and it must draw the same.
// The API is stubbed from captured fixtures and keeps the save's place as the server does (render/place-stub.mjs). The
// control serves the place without its screens, as before places held them, and must be caught; the first catch is
// enough. Usage: npm run build && node render/reload.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SCREENS } from './screens.mjs';
import { drawn, enter, reach, settle, stub } from './place-stub.mjs';

const tap = (action) => ({ do: 'tap', action });
const pencil = { do: 'pencil' };
const COVERING = SCREENS.filter((s) => s.name !== 'days gone by' && !s.name.includes('walked through')
  && s.steps.some((step) => step.do === 'tap' && step.action !== 'go_on'));
const CHANGES = {
  grimoire: [{ do: 'click', at: '[data-control="turn"]', last: true }],
  shelves: [{ do: 'click', at: '.jar' }, { do: 'click', at: '.jar', nth: 1 }, { do: 'click', at: '.jar', nth: 2 }],
  'mortar, asking who the tea is for': [{ do: 'click', at: '.for-whom input', last: true }],
  threading: [pencil, pencil, pencil], diagnosis: [pencil, pencil], bottle: [pencil, pencil], forgetting: [pencil], unthreading: [pencil, pencil],
};
const NIGHT = 'backroom/fixtures/night_at_wat';
const EXTRA = [
  ...['open_calendar', 'open_window', 'open_jars'].map((action) => ({ name: `back room, ${action}`, state: NIGHT, steps: [tap('to_back_room'), tap(action)], change: [] })),
  { name: 'back room, grimoire', state: NIGHT, steps: [tap('to_back_room'), tap('open_grimoire')], change: CHANGES.grimoire },
  { name: 'opening, signed and reading', raw: JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8')),
    result: 'opening/fixtures/named_result', steps: [], change: [{ do: 'sign' }, { do: 'line' }, { do: 'line' }] },
];
const CASES = [...COVERING.map((s) => ({ ...s, change: CHANGES[s.name] ?? [] })), ...EXTRA]
  .filter((s) => process.env.ONLY === undefined || s.name.startsWith(process.env.ONLY));

/** One change: a click, the next pencil mark the surface allows (its guide's target first), signing, the next line. */
async function change(page, step) {
  const live = '#game > .layer:not([hidden])';
  if (step.do === 'click') {
    const all = page.locator(`${live} ${step.at}`);
    await (step.last ? all.last() : all.nth(step.nth ?? 0)).click();
  } else if (step.do === 'pencil') {
    const skip = /^(back|leave|clear|commit|seal|undo)/;
    const keys = await page.$$eval(`${live} button[data-key]`, (bs) => bs.map((b) => [b.dataset.key, b.classList.contains('target')]));
    const key = (keys.find(([k, t]) => t && !skip.test(k)) ?? keys.find(([k]) => !skip.test(k)))?.[0];
    // the tap itself, not where the surface lays the control out: a ring's places may sit under its guide
    if (key !== undefined) await page.$eval(`${live} button[data-key="${key}"]`, (b) => b.click());
  } else if (step.do === 'sign') {
    await page.fill('.sign-form input', 'Ysolde');
    await page.click('.sign-form .sign');
    await page.waitForSelector('.opening-page');
  } else if (step.do === 'line') await page.locator('.opening-page button').last().click();
  await settle(page);
}

/** One case: whether its change showed, and whether a reload drew the same; or the error that stopped it. */
async function reloads(browser, screen, keeps) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  try {
    await stub(page, screen, keeps);
    await page.goto('http://gb.test/');
    if (screen.raw) await page.click('[data-plate="door"]');
    else await enter(page);
    await reach(page, screen.steps);
    await page.waitForTimeout(250);
    const found = await drawn(page);
    for (const step of screen.change) await change(page, step);
    await page.waitForTimeout(250);
    const before = await drawn(page);
    await page.goto('http://gb.test/');
    await enter(page);
    await page.waitForTimeout(400);
    const after = await drawn(page);
    if (process.env.SHOW === screen.name) console.log(`--${keeps} before\n${before}\n--after\n${after}`);
    return { changed: screen.change.length === 0 || found !== before, same: before === after };
  } finally {
    await page.close();
  }
}

const started = Date.now();
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = CASES.length >= 20 || process.env.ONLY !== undefined;
if (!ok) lines.push(`only ${CASES.length} cases`);
for (let i = 0; i < CASES.length; i += 6) {
  const batch = CASES.slice(i, i + 6);
  const got = await Promise.all(batch.map((s) => reloads(browser, s, 'all').catch((e) => String(e.message).split('\n')[0])));
  batch.forEach((s, j) => {
    const r = got[j];
    const good = typeof r !== 'string' && r.changed && r.same;
    if (!good) ok = false;
    lines.push(`${s.name}: ${typeof r === 'string' ? `error ${r}` : !r.changed ? 'the change drew nothing new' : r.same ? 'same' : 'DIFFERENT'}`);
  });
}
// The control: a place that drops its screens. It must be caught; the first catch is enough.
let caught = null;
for (const screen of CASES) {
  const r = await reloads(browser, screen, 'reading').catch(() => null);
  if (r !== null && !r.same) { caught = screen.name; break; }
}
if (caught === null) ok = false;
lines.push(`control, a place without its screens: ${caught === null ? 'MISSED' : `caught at "${caught}"`}`);
await browser.close();
for (const line of lines) console.log(line);
console.log(`${CASES.length} cases in ${((Date.now() - started) / 1000).toFixed(1)} s`);
process.exit(ok ? 0 : 1);
