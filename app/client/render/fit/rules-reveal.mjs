// A real-browser check that opening the keeping's Rules brings the list into view on a short phone (390x600: the list
// used to open below the fold with nothing to say so), and that a screen tall enough to show it is left where it was.
// The page is the built bundle with its API stubbed from the captured keeping, unguided, so it needs no server and no art.
// Usage: npm run build && node render/fit/rules-reveal.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

const SCREEN = SCREENS.find((s) => s.name === 'threading');
ROUTES['/api/threadings/'] = { ...JSON.parse(readFileSync('test/threading/fixtures/kit_keeping.json', 'utf8')), guide: [] };
const SHORT = [390, 600];
const TALL = [1280, 900];
// The reveal removed: the page's scrollIntoView does nothing.
const NO_SCROLL = () => { Element.prototype.scrollIntoView = () => undefined; };

/** Opens the Rules by a tap and says where the list ended up: its bottom against the viewport, and how far the layer scrolled. */
async function opened(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  if (plant) await page.addInitScript(plant);
  await stub(page, SCREEN);
  await reach(page, SCREEN);
  await page.click('details.rules summary');
  await page.waitForTimeout(150);
  const got = await page.evaluate(() => ({
    open: document.querySelector('details.rules').open,
    bottom: document.querySelector('details.rules ul').getBoundingClientRect().bottom,
    scrolled: document.querySelector('.threading-layer').scrollTop,
    vh: innerHeight,
  }));
  await page.close();
  return got;
}

const problems = (got, size, scrolls) => {
  const out = [];
  if (!got.open) out.push('the rules did not open');
  if (got.bottom > got.vh) out.push(`the list ends at ${Math.round(got.bottom)} in a ${got.vh} high screen`);
  if (scrolls && got.scrolled === 0) out.push('the layer did not scroll');
  if (!scrolls && got.scrolled !== 0) out.push(`a screen that fits scrolled by ${got.scrolled}`);
  return out;
};

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const [size, scrolls] of [[SHORT, true], [TALL, false]]) {
  const bad = problems(await opened(browser, size), size, scrolls);
  console.log(`${size.join('x')}: ${bad.length === 0 ? 'ok' : bad.join('; ')}`);
  if (bad.length > 0) failed = true;
}
const caught = problems(await opened(browser, SHORT, NO_SCROLL), SHORT, true);
console.log(`${SHORT.join('x')}, plant "scroll removed": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
if (caught.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
