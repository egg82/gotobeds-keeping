// A real-browser check that the ledger's owed note never sits under the counter's talk: on day 1, with Bryony's sleep tea
// owed and a customer at the counter, the note's box meets no box of the slip or its choices and stays inside the ledger, at
// the widths between a phone and a tablet (the note once overlapped the "Let <name> go" button there; the rows were
// squeezed to the viewport).
// The page is the built bundle with its API stubbed from a captured fixture, so it needs no server and no bought art.
// Usage: npm run build && node render/fit/wall-note.mjs
import { chromium } from 'playwright-core';
import { reach, stub } from '../stage.mjs';

const SCREEN = { name: 'a customer at the counter, Bryony\'s tea owed', state: 'counter/fixtures/owing/wall_note_customer', steps: [{ do: 'read' }] };
const SIZES = [[390, 844], [450, 844], [500, 844], [600, 844], [768, 1024]];
// The old rows put back: the strip's and the ledger's rows squeezed to their share of the viewport, and the talk allowed to
// shrink under its content.
const SQUEEZED = '.counter-layer[data-layout="tall"] { grid-template-rows: none !important; } [data-layout="tall"] .counter { grid-template-rows: minmax(0, 1fr) minmax(0, 1fr) minmax(14em, 42%) calc(var(--u) * 23px) !important; } [data-layout="tall"] .talk { min-height: 0 !important; }';

/** What the note meets: the boxes of the slip and its choices that intersect it, and whether it leaves the ledger. */
function measure() {
  const box = (e) => e.getBoundingClientRect();
  const note = box(document.querySelector('.ledger .note'));
  const band = box(document.querySelector('.ledger-col'));
  const meets = [...document.querySelectorAll('.talk .slip, .talk .choices .obj')].filter((e) => {
    const b = box(e);
    return note.left < b.right && b.left < note.right && note.top < b.bottom && b.top < note.bottom;
  }).map((e) => e.getAttribute('data-action') ?? e.className.split(' ')[0]);
  return { meets, spills: note.bottom > band.bottom + 0.5, cw: document.documentElement.clientWidth };
}

async function noteAt(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, SCREEN);
  await reach(page, SCREEN);
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  const got = await page.evaluate(measure);
  await page.close();
  const out = got.meets.map((m) => `the note is under ${m}`);
  if (got.spills) out.push('the note runs out of the ledger');
  if (got.cw !== width) out.push(`laid out at ${got.cw}, not ${width}`);
  return out;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await noteAt(browser, size);
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
}
const caught = await noteAt(browser, SIZES[2], SQUEEZED);
console.log(`${SIZES[2][0]} wide, plant "rows squeezed to the viewport": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
if (caught.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
