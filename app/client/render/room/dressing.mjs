// A real-browser check of the room's dressing (docs/decisions/presentation.md, "The room changes with the story"), with
// every place dressed at once: each piece stands inside the room's wall or on the counter's front edge, and no piece on
// the counter touches the stock or a control, at the desk and on a phone. And a phone's empty back wall: "Nothing hangs
// here yet." stands under the beam, between the window and the hearth, touching neither. The page is the built bundle
// with its API stubbed from captured fixtures, so it needs no server and no bought art; a sprite with no art keeps its
// size. Planted breakages must be caught. Usage: npm run build && node render/room/dressing.mjs
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

const DRESSED = SCREENS.find((s) => s.name === 'resting, the fullest stock, every place dressed');
const BARE = { name: 'back room, an empty wall', state: 'counter/fixtures/night_empty_counter', steps: [{ do: 'tap', action: 'to_back_room' }, { do: 'wait', for: '.keepings .bare' }] };
const VIEWS = [[1280, 633], [390, 844]];

/** Runs in the page: what is wrong with the front room's dressing as drawn. */
function frontProblems() {
  const box = (e) => e.getBoundingClientRect();
  const shown = (e) => e.checkVisibility() && box(e).width > 0;
  const inside = (a, b) => a.left >= b.left - 1 && a.right <= b.right + 1 && a.top >= b.top - 1 && a.bottom <= b.bottom + 1;
  const meet = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const room = document.querySelector('.counter:not(.back)');
  const wall = box(room.querySelector('.band-top'));
  const top = box(room.querySelector('.surface'));
  const out = [];
  const pieces = [...room.querySelectorAll('[data-place]')].filter(shown);
  if (pieces.length === 0) out.push('no dressed piece is shown');
  for (const p of pieces) {
    const onCounter = p.dataset.place.startsWith('counter.');
    if (!inside(box(p), onCounter ? top : wall)) out.push(`${p.dataset.place} stands outside the ${onCounter ? 'counter top' : 'wall'}`);
    if (!onCounter) continue;
    const blocked = [...room.querySelectorAll('.surface .trays, .surface .obj, .surface .tray')].filter(shown).find((c) => meet(box(p), box(c)));
    if (blocked !== undefined) out.push(`${p.dataset.place} touches ${blocked.className}`);
  }
  return out;
}

/** Runs in the page: what is wrong with the empty back wall's caption. */
function bareProblems() {
  const box = (e) => e.getBoundingClientRect();
  const meet = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const back = document.querySelector('.counter.back');
  const bare = box(back.querySelector('.keepings .bare'));
  const wall = back.querySelector('.keepings');
  const beam = box(wall).top + parseFloat(getComputedStyle(wall, '::before').height);
  const out = [];
  if (meet(bare, box(back.querySelector('.win')))) out.push('the caption touches the window');
  if (meet(bare, box(back.querySelector('.rm-hearth-corner .hearth')))) out.push('the caption touches the hearth');
  if (bare.top < beam) out.push('the caption is over the beam');
  return out;
}

async function drawn(browser, screen, [width, height], check, plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, screen);
  await reach(page, screen);
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  const found = await page.evaluate(check);
  await page.close();
  return found;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
const judge = (name, found) => { lines.push(`${name}: ${found.length === 0 ? 'ok' : found.join('; ')}`); ok &&= found.length === 0; };
for (const view of VIEWS) judge(`every place dressed, ${view[0]}`, await drawn(browser, DRESSED, view, frontProblems));
judge('an empty back wall, 390', await drawn(browser, BARE, [390, 844], bareProblems));
const PLANTS = [
  ['the counter\'s pieces moved up into the stock', DRESSED, [1280, 633], frontProblems, '.rm-things { bottom: 45% !important; right: 60% !important; }'],
  ['the caption pushed against the hearth', BARE, [390, 844], bareProblems, '[data-layout="tall"] .keepings .bare { margin-left: auto !important; margin-right: 0 !important; } [data-layout="tall"] .keepings.pegged:has(> .bare) { padding-right: 0 !important; }'],
];
for (const [name, screen, view, check, css] of PLANTS) {
  const caught = (await drawn(browser, screen, view, check, css)).length > 0;
  lines.push(`plant "${name}": ${caught ? 'caught' : 'MISSED'}`);
  ok &&= caught;
}
await browser.close();
console.log(lines.join('\n'));
process.exit(ok ? 0 : 1);
