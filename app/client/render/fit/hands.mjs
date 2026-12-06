// A real-browser check that the grimoire's two hands read apart: on a page holding both, Ebba's lines (hand: ebba) and the
// shopkeeper's (hand: mine) differ in font face and in colour, and Ebba's is slanted, at a phone's width and a desktop's.
// The page is the built bundle with its API stubbed from a captured fixture, so it needs no server and no bought art.
// Usage: npm run build && node render/fit/hands.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

ROUTES['/api/saves/1/grimoire'] = JSON.parse(readFileSync('test/grimoire/fixtures/lettice_named.json', 'utf8'));
const SCREEN = { name: 'the grimoire', state: 'counter/fixtures/empty_counter', steps: [{ do: 'tap', action: 'open_grimoire' }] };
const SIZES = [[390, 844], [1280, 900]];
// Ebba's hand put back as the shopkeeper's: same face and ink as the lines beside it.
const ONE_HAND = '.grimoire-sheet .ebba { font-family: var(--pixel) !important; color: var(--g1) !important; font-style: normal !important; }';

/** How the first Ebba line and the first shopkeeper line on the page are drawn, or what is missing. */
function measure() {
  const ebba = document.querySelector('.g-leaf .margin.ebba');
  const mine = document.querySelector('.g-leaf .hyp li:not(.margin):not(.is-blank) .words');
  if (ebba === null || mine === null) return { missing: ebba === null ? 'an Ebba line' : 'a shopkeeper line' };
  const [e, m] = [getComputedStyle(ebba), getComputedStyle(mine)];
  return { face: [e.fontFamily, m.fontFamily], ink: [e.color, m.color], slant: e.fontStyle };
}

async function problems(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, SCREEN);
  await reach(page, SCREEN);
  await page.locator('.g-nav button[aria-pressed]').last().click();
  await page.locator('.g-nav button[aria-label^="Next"]').click();
  if (plant) await page.addStyleTag({ content: plant });
  await page.waitForTimeout(50);
  const got = await page.evaluate(measure);
  await page.close();
  if (got.missing !== undefined) return [`no ${got.missing} on the page`];
  const out = [];
  if (got.face[0] === got.face[1]) out.push('the two hands share a font face');
  if (got.ink[0] === got.ink[1]) out.push('the two hands share a colour');
  if (got.slant !== 'italic') out.push('Ebba is not slanted');
  return out;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await problems(browser, size);
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
}
const caught = await problems(browser, SIZES[0], ONE_HAND);
console.log(`${SIZES[0][0]} wide, plant "one hand": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
if (caught.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
