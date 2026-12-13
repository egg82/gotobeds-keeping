// A real-browser check that a slack ring tapped on the back-room wall brings its night slip wholly into view, clear of
// the bottom bar that sticks over a phone's page (#963): by element boxes, never by looking at a picture. On a 260-wide
// phone the slip once scrolled to the page's foot and sat half under the bar. The page is the built bundle with its API
// stubbed from captured fixtures, so it needs no server and no bought art. A planted scroller that lets the bar cover
// what scrolls into view must be caught. Usage: npm run build && node render/room/chosen-slip.mjs
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const SIZES = [[260, 700], [390, 844]];
const screen = SCREENS.find((s) => s.name === 'back room, a ring due this week on the night list');

/** Runs in the page: the chosen slip, the bar and the viewport, as boxes. */
function measure() {
  const box = (e) => { if (e === null) return null; const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom }; };
  return { slip: box(document.querySelector('.work-slip.chosen')), bar: box(document.querySelector('.counter.back > .shelf')), height: innerHeight };
}

/** The reasons the chosen slip is not wholly in view above the bar, empty when it is. */
export function problems({ slip, bar, height }) {
  if (slip === null || bar === null) return ['the tap chose no slip, or the room drew no bar'];
  const floor = Math.min(bar.top, height);
  return [
    ...(slip.bottom > floor + 0.5 ? [`the chosen slip runs ${Math.round(slip.bottom - floor)}px under the bar`] : []),
    ...(slip.top < -0.5 ? [`the chosen slip runs ${Math.round(-slip.top)}px above the view`] : []),
  ];
}

async function drawn(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, screen);
  await reach(page, screen);
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  await page.click('.keepings .pick');
  await settle(page);
  const got = await page.evaluate(measure);
  await page.close();
  return problems(got);
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
for (const size of SIZES) {
  const found = await drawn(browser, size);
  lines.push(`${size[0]}x${size[1]}: ${found.length === 0 ? 'ok' : found.join('; ')}`);
  ok &&= found.length === 0;
}
const caught = await drawn(browser, [260, 700], '.counter-layer { scroll-padding-bottom: 0 !important; }');
lines.push(`260x700, plant "the scroller keeps nothing clear of the bar": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
ok &&= caught.length > 0;
await browser.close();
console.log(lines.join('\n'));
process.exit(ok ? 0 : 1);
