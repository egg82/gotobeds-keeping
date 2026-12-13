// A real-browser check that on a phone a scene's outdoor picture (the marsh view) takes the top of the page, with the week
// strip directly under it: the picture ends where the strip begins and its posts begin near its top, so no empty band lies
// above the view and the picture is not left under the scene's card (#1016). Run on the "scene end" screen, whose line has the
// causeway for its backdrop. The page is the built bundle with its API stubbed from captured fixtures and no art.
// FRAMES=<dir> saves a picture at each size, ASSETS=<assets volume> draws them with the art. Usage: npm run build && node render/fit/scene-band.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

const SCREEN = SCREENS.find((s) => s.name === 'scene end');
const SIZES = [[260, 563], [390, 844]];
const DESKTOP = [1280, 900];
// The page as it was: the picture an absolute pane over the wall, the strip and the counter top.
const OLD = 'html .counter > .scene-pane { position: absolute !important; inset: 0 !important; height: auto !important; grid-row: wall-start / top-end !important; }';

/** In the page: where the picture lies against the strip, and how far down its first post stands. */
function measure() {
  const box = (e) => e.getBoundingClientRect();
  const pane = document.querySelector('.scene-pane:not(.none)');
  const strip = document.querySelector('.ledger-col');
  const posts = [...pane.querySelectorAll('.view .post')].map((p) => box(p).top - box(pane).top);
  return { top: box(pane).top, bottom: box(pane).bottom, height: box(pane).height, strip: box(strip).top, firstPost: Math.min(...posts), backdrop: pane.dataset.backdrop };
}

/** The reasons a phone's picture is not at the top with the strip under it. */
export function problems(got) {
  const out = [];
  if (got.backdrop !== 'window') out.push(`the scene's picture is "${got.backdrop}", not the causeway`);
  if (got.top > 1) out.push(`the picture starts ${Math.round(got.top)}px down the page`);
  if (got.bottom > got.strip + 1) out.push(`the picture runs ${Math.round(got.bottom - got.strip)}px behind the strip`);
  if (got.strip - got.bottom > 1) out.push(`${Math.round(got.strip - got.bottom)}px of room lies between the picture and the strip`);
  if (got.firstPost > got.height / 2) out.push(`the first post stands ${Math.round(got.firstPost)}px down a ${Math.round(got.height)}px picture: an empty band above the view`);
  return out;
}

async function drawn(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, SCREEN);
  await reach(page, SCREEN);
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  await page.waitForTimeout(100);
  if (process.env.FRAMES !== undefined && plant === undefined) {
    await page.evaluate(() => { for (const e of document.querySelectorAll('.counter-layer')) e.scrollTop = 0; });
    await page.screenshot({ path: `${process.env.FRAMES}/scene-band-${width}.png` });
  }
  const got = await page.evaluate(measure);
  await page.close();
  return got;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const bad = problems(await drawn(browser, size));
  console.log(`${size.join('x')}: ${bad.length === 0 ? 'ok' : bad.join('; ')}`);
  if (bad.length > 0) failed = true;
}
// A desktop picture still covers the wall and the counter top beside the ledger: the page's own layout, untouched.
const wide = await drawn(browser, DESKTOP);
console.log(`${DESKTOP.join('x')}: the picture is ${Math.round(wide.height)} high`);
if (wide.height < 400) failed = true;
const caught = problems(await drawn(browser, SIZES[1], OLD));
console.log(`390x844, plant "the old layout": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
if (caught.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
