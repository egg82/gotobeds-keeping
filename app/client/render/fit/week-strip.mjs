// A real-browser check of the week strip at the head of the ledger column, on a phone and on a wide screen: seven cells
// side by side inside the column, every label inside its own cell, the cart line whole under them, the strip clear of the plaque under it, and a day that
// passes drawn apart from a day play lands on. The page is the built bundle with its API stubbed from a captured week
// (a commission lapsing, Wednesday and Thursday passing), so it needs no server and no bought art.
// Usage: npm run build && node render/fit/week-strip.mjs
import { chromium } from 'playwright-core';
import { reach, stub } from '../stage.mjs';

const SCREEN = { name: 'a week with a deadline and two passing days', state: 'counter/fixtures/lapse/state_commission_lapsing', steps: [{ do: 'read' }] };
// The first week: the Inspector, the longest first name, on Thursday.
const FIRST_WEEK = { name: 'the first week, the Inspector on Thursday', state: 'counter/fixtures/empty_counter', steps: [] };
// [CSS width, CSS height, device pixel ratio]: a phone and a wide screen at 100%, then a phone at 150% browser zoom (390 / 1.5)
// and the 1080p laptop at 150%, then the desktop widths 1280 and 1440 at 100% and 150%, the sizes players meet it at.
const SIZES = [[390, 844, 1], [1280, 720, 1], [260, 563, 1.5], [1280, 633, 1.5], [1440, 810, 1], [1440, 720, 1.5]];
// The cells given a width of their own: the seven no longer share the column.
const WIDE_CELLS = '.weekstrip { grid-template-columns: repeat(7, 12em) !important; }';
// A passing day drawn as a played one: the same board, rule and ink.
// The cart line squeezed into a clipped box.
const CLIPPED_LINE = '.weekcart { width: 3em !important; height: 1em !important; overflow: hidden !important; white-space: nowrap !important; }';
// Every label at the full size, wider than its cell.
const FULL_SIZE = '.weekstrip .what, .weekstrip .due { font-size: .9em !important; }';
const ALIKE = '.weekstrip .passes { background: var(--g2) !important; border-top: calc(var(--u) * .7px) solid var(--g5) !important; color: var(--g8) !important; }';

/** What is wrong with the strip as laid out: cells off the column, a label outside its cell, a strip over the plaque. */
function measure(mixed) {
  const box = (e) => e.getBoundingClientRect();
  const strip = document.querySelector('.weekstrip');
  if (strip === null) return { problems: ['no week strip'], cw: document.documentElement.clientWidth };
  const col = box(document.querySelector('.ledger-col'));
  const s = box(strip);
  const cells = [...strip.querySelectorAll('.day')];
  const problems = [];
  if (cells.length !== 7) problems.push(`${cells.length} cells, not 7`);
  const right = Math.max(...cells.map((c) => box(c).right));
  if (s.left < col.left - 0.5 || right > col.right + 0.5 || right > document.documentElement.clientWidth + 0.5) problems.push('the strip runs out of the column');
  if (mixed && (!cells.some((c) => c.classList.contains('passes')) || !cells.some((c) => c.classList.contains('played')))) problems.push('played and passing days are not both drawn');
  const [played, passes] = [cells.find((c) => c.classList.contains('played') && !c.classList.contains('today')), cells.find((c) => c.classList.contains('passes'))];
  const look = (e) => { const c = getComputedStyle(e); return [c.backgroundColor, c.borderTopStyle, c.borderTopColor, c.color].join('|'); };
  if (played && passes && look(played) === look(passes)) problems.push('a passing day looks like a played one');
  for (const c of cells) {
    const b = box(c);
    for (const l of c.querySelectorAll('.what, .due')) {
      const lb = box(l);
      if (lb.right > b.right + 0.5 || l.scrollWidth > l.clientWidth + 1) problems.push(`"${l.textContent}" runs out of its cell`);
    }
  }
  const textLeft = (c) => {
    const r = document.createRange();
    const walk = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
    let left = Infinity;
    for (let n = walk.nextNode(); n !== null; n = walk.nextNode()) {
      if (n.textContent.trim() === '' || n.parentElement.closest('.sr') !== null) continue;
      r.selectNodeContents(n);
      left = Math.min(left, r.getBoundingClientRect().left);
    }
    return left - box(c).left;
  };
  const today = cells.find((c) => c.classList.contains('today'));
  const others = cells.filter((c) => c !== today).map(textLeft).filter(Number.isFinite);
  if (today !== undefined && others.length > 0) {
    const bar = parseFloat(getComputedStyle(today).boxShadow.match(/(-?[\d.]+)px/g)[0]);
    const gap = textLeft(today) - bar;
    if (textLeft(today) < bar - 0.5) problems.push('today\'s text starts inside its bar');
    else if (gap < Math.min(...others) - 0.5) problems.push(`today's text is ${gap.toFixed(1)}px from its bar, the other days' ${Math.min(...others).toFixed(1)}px from their edge`);
  }
  const line = document.querySelector('.weekcart');
  if (line === null) problems.push('no cart line under the strip');
  else {
    const l = box(line);
    if (l.top < s.bottom - 0.5) problems.push('the cart line is over the strip');
    if (l.left < col.left - 0.5 || l.right > col.right + 0.5) problems.push('the cart line runs out of the column');
    if (line.scrollWidth > line.clientWidth + 1 || line.scrollHeight > line.clientHeight + 1) problems.push('the cart line is clipped');
  }
  const plaque = document.querySelector('.plaque');
  if (plaque !== null && box(plaque).top < s.bottom - 0.5) problems.push('the strip is over the plaque');
  return { problems, cw: document.documentElement.clientWidth };
}

async function stripAt(browser, [width, height, dpr], plant, screen = SCREEN) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: dpr });
  await stub(page, screen);
  await reach(page, screen);
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  const got = await page.evaluate(measure, screen === SCREEN);
  await page.close();
  if (got.cw !== width && !plant) got.problems.push(`laid out at ${got.cw}, not ${width}`);
  return got.problems;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const screen of [SCREEN, FIRST_WEEK]) {
  for (const size of SIZES) {
    const real = await stripAt(browser, size, undefined, screen);
    console.log(`${screen === SCREEN ? 'lapse' : 'first week'}, ${size[0]} wide at ${size[2] * 100}%: ${real.length === 0 ? 'ok' : real.join('; ')}`);
    if (real.length > 0) failed = true;
  }
}
for (const [name, css, screen] of [['cells given widths of their own', WIDE_CELLS, SCREEN], ['a passing day drawn as a played one', ALIKE, SCREEN], ['the cart line clipped', CLIPPED_LINE, SCREEN], ['labels at full size', FULL_SIZE, FIRST_WEEK]]) {
  const caught = await stripAt(browser, SIZES[1], css, screen);
  console.log(`${SIZES[1][0]} wide, plant "${name}": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
  if (caught.length === 0) failed = true;
}
await browser.close();
process.exit(failed ? 1 : 0);
