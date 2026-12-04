// Leaving to the menu and coming back draws exactly what was drawn (#537). Every screen in render/screens.mjs is reached
// by its taps; wherever Menu can be pressed, what is drawn is read, Menu is pressed, the save is entered again by the
// door, and what is drawn then must be the same. The days-gone-by pages, which cover Menu, are read across a reload of
// the page instead. The API is stubbed from captured fixtures and keeps the save's place as the server does
// (render/place-stub.mjs), so it needs no server and no bought art. The control serves a place
// that is always the start of the beat, as every save had before places were kept, and the check must catch it.
// Usage: npm run build && node render/resume.mjs
import { chromium } from 'playwright-core';
import { SCREENS } from './screens.mjs';
import { drawn, enter, reach, stub } from './place-stub.mjs';

/** Menu, when it can be pressed: drawn, live and on top where it sits. */
const menuOpen = (page) => page.evaluate(() => {
  const menu = document.querySelector('[data-action="menu"]');
  if (menu === null || menu.getAttribute('aria-disabled') !== null || menu.closest('.layer')?.hidden) return false;
  const r = menu.getBoundingClientRect();
  const hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
  return hit !== null && menu.contains(hit);
});

/** One screen's round trip: null when Menu cannot be pressed there, else whether the return drew the same. */
async function roundTrip(browser, screen, forgets) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  try {
    await stub(page, screen, forgets ? 'nothing' : 'all');
    await page.goto('http://gb.test/');
    await enter(page);
    await reach(page, screen.steps);
    await page.waitForTimeout(250);
    const before = await drawn(page);
    const pages = (await page.locator('.passed-sheet').count()) > 0;
    if (pages) await page.goto('http://gb.test/');
    else if (await menuOpen(page)) await page.click('[data-action="menu"]');
    else return null;
    await enter(page);
    const after = await drawn(page);
    if (process.env.SHOW === screen.name) console.log(`--before\n${before}\n--after\n${after}`);
    return before === after;
  } finally {
    await page.close();
  }
}

/** The screens at the counter itself, and the days-gone-by pages: a sheet or a working covers Menu, so a round trip
 * there would check nothing. */
const AT_COUNTER = SCREENS.filter((s) => s.name === 'days gone by'
  || s.steps.every((step) => step.do === 'read' || (step.do === 'tap' && step.action === 'go_on')));

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
let checked = 0;
for (let i = 0; i < AT_COUNTER.length; i += 6) {
  const batch = AT_COUNTER.slice(i, i + 6);
  const got = await Promise.all(batch.map((s) => roundTrip(browser, s, false).catch((e) => `error ${String(e.message).split('\n')[0]}`)));
  batch.forEach((s, j) => {
    const same = got[j];
    if (same === null) return;
    checked += 1;
    if (same !== true) ok = false;
    lines.push(`${s.name}: ${same === true ? 'same' : same === false ? 'DIFFERENT' : same}`);
  });
}
if (checked < 10) { ok = false; lines.push(`only ${checked} screens could reach Menu`); }
// The control: a place always at the start of the beat, as before. It must be caught; the first catch is enough.
let caught = null;
for (const screen of AT_COUNTER) {
  if ((await roundTrip(browser, screen, true).catch(() => null)) === false) { caught = screen.name; break; }
}
if (caught === null) ok = false;
lines.push(`control, a place that always starts the beat: ${caught === null ? 'MISSED' : `caught at "${caught}"`}`);
await browser.close();
for (const line of lines) console.log(line);
process.exit(ok ? 0 : 1);
