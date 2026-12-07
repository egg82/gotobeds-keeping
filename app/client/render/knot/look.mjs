// A daylight knot is drawn as one open, slack thread lying across the surface with tied knots along it in order and a
// loose end trailing down past each end place, in the case's own thread colour, and shows none of the night keeping's
// circle, white cord, round sockets or amber stretches; the keeping beside it still does. No caption touches the thread
// or another caption, at 1280 and at 390, for four places and for five. SHOTS=<dir> saves the frames.
// Usage: npm run build && node render/knot/look.mjs
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const screen = SCREENS.find((s) => s.name === 'threading');
const kit = { ...ROUTES['/api/threadings/'], guide: [] };
const wool = { id: 'wool', name: 'Red wool from the dairy', kind: 'hold', names: null, asks: false, rule: 'Holds what the charms beside it name.' };
const TABLES = {
  knot: { ...kit, everyday: true, thread: '#524d46' },
  knot5: { ...kit, everyday: true, thread: '#524d46', places: 5, charms: [...kit.charms, wool] },
  keeping: kit,
};
const RINGS = { knot: ['tooth', 'bit', 'feather', 'grass'], knot5: ['tooth', 'bit', 'feather', 'grass', 'wool'], keeping: ['tooth', 'bit', 'feather', 'grass'] };
const ROUND = ':is(.th-ring, .th-knot)';

/** In the page: every caption box against the thread (sampled along it) and against each other, and the thread's two ends. */
const MEASURE = () => {
  const path = document.querySelector('.th-knot .thread');
  const m = path.getScreenCTM();
  const pts = [];
  for (let l = 0; l <= path.getTotalLength(); l += 2) {
    const p = path.getPointAtLength(l);
    pts.push([m.a * p.x + m.c * p.y + m.e, m.b * p.x + m.d * p.y + m.f]);
  }
  const caps = [...document.querySelectorAll('.th-knot .cap')].map((e) => e.getBoundingClientRect());
  const touches = (r) => pts.some(([x, y]) => x > r.left && x < r.right && y > r.top && y < r.bottom);
  let overlap = 0;
  caps.forEach((a, i) => caps.slice(i + 1).forEach((b) => { if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) overlap++; }));
  const [a, b] = [pts[0], pts[pts.length - 1]];
  const box = document.querySelector('.th-knot').getBoundingClientRect();
  return {
    caps: caps.length, onPath: caps.filter(touches).length, overlap,
    apart: Math.hypot(a[0] - b[0], a[1] - b[1]) > box.width / 2,
    clipped: caps.filter((r) => r.left < 0 || r.right > innerWidth).length,
  };
};
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };

async function frame(name, width, height, tie, plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  const asked = [];
  page.on('request', (r) => { if (/\/assets\/rings\/(cord|arc|socket)/.test(r.url())) asked.push(new URL(r.url()).pathname); });
  await stub(page, screen);
  await page.route('**/api/threadings/**', (route) => route.fulfill({ json: TABLES[name] }));
  await reach(page, screen);
  if (tie) {
    for (const [at, charm] of RINGS[name].entries()) {
      await page.click(`[data-key="charm-${charm}"]`);
      await page.click(`[data-key="place-${at}"]`);
    }
  }
  await settle(page);
  const got = await page.evaluate((round) => ({
    thread: getComputedStyle(document.querySelector(`${round} .thread`) ?? document.body).stroke,
    sockets: document.querySelectorAll(`${round} .sk`).length,
    bare: document.querySelectorAll(`${round} .knot-bare`).length,
    held: document.querySelectorAll(`${round} .knot-held`).length,
    path: document.querySelector(`${round} .thread`)?.getAttribute('d') ?? '',
    amber: [...document.querySelectorAll(`${round} svg *`)].filter((n) => /232, 168, 78/.test(getComputedStyle(n).stroke)).length,
  }), ROUND);
  if (name !== 'keeping') got.measure = await page.evaluate(MEASURE);
  if (plant !== undefined) {
    await page.evaluate((how) => {
      const spots = [...document.querySelectorAll('.th-knot .spot')];
      if (how === 'caption') { spots[1].className = 'spot up'; spots[1].style.left = spots[0].style.left; spots[1].style.top = spots[0].style.top; }
      else { const cap = spots[0].querySelector('.cap'); cap.style.position = 'relative'; cap.style.top = '-40px'; }
    }, plant);
    got.planted = await page.evaluate(MEASURE);
  }
  if (process.env.SHOTS !== undefined) {
    mkdirSync(process.env.SHOTS, { recursive: true });
    await page.screenshot({ path: `${process.env.SHOTS}/knot-look-${name}-${tie ? 'tied' : 'cold'}${plant ? `-planted-${plant}` : ''}-${width}.png` });
  }
  await page.close();
  got.cord = asked.some((u) => u.endsWith('/rings/cord.png'));
  got.spans = got.path.split(/(?=[MQ])/).map((c) => c[0]).join('');
  return got;
}

const clear = (m) => m.caps > 0 && m.onPath === 0 && m.overlap === 0 && m.clipped === 0 && m.apart;
for (const [width, height] of [[1280, 800], [390, 844]]) {
  const cold = await frame('knot', width, height, false);
  check(`${width}px cold knot: thread in the case's colour, four bare places, one open line of five stretches (${JSON.stringify(cold)})`,
    cold.thread === 'rgb(82, 77, 70)' && cold.bare === 4 && cold.held === 0 && cold.cord === false && cold.sockets === 0 && cold.amber === 0
    && cold.spans === 'MQQQQQ' && cold.measure.apart);
  const tied = await frame('knot', width, height, true);
  check(`${width}px the same case draws the same thread twice`, tied.path === cold.path);
  check(`${width}px tied knot: four knots held, no cord circle, no amber (${JSON.stringify(tied)})`,
    tied.held === 4 && tied.bare === 0 && tied.cord === false && tied.sockets === 0 && tied.amber === 0);
  check(`${width}px four places: no caption touches the thread or another caption, none clipped (${JSON.stringify(tied.measure)})`, clear(tied.measure));
  const five = await frame('knot5', width, height, true);
  check(`${width}px five places: no caption touches the thread or another caption, none clipped (${JSON.stringify(five.measure)})`,
    five.held === 5 && clear(five.measure));
  for (const how of ['caption', 'thread']) {
    const planted = await frame('knot', width, height, true, how);
    check(`${width}px a caption planted ${how === 'caption' ? 'on another' : 'over the thread'} is caught (${JSON.stringify(planted.planted)})`,
      !clear(planted.planted) && (how === 'caption' ? planted.planted.overlap > 0 : planted.planted.onPath > 0));
  }
  const keeping = await frame('keeping', width, height, true);
  check(`${width}px night keeping: the cut cord (asked for: a missing art file drops its img) and round sockets (${JSON.stringify(keeping)})`, keeping.cord && keeping.sockets === 4 && keeping.held === 0);
}
await browser.close();
for (const l of lines) console.log(l);
process.exit(ok ? 0 : 1);
