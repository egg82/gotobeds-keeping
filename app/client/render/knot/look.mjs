// A daylight knot is drawn as an open thread with tied knots and two loose ends, in the case's own thread colour, and
// shows none of the night keeping's white circle, round sockets or amber stretches; the keeping beside it still does.
// SHOTS=<dir> saves the frames. Usage: npm run build && node render/knot/look.mjs
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const screen = SCREENS.find((s) => s.name === 'threading');
const kit = { ...ROUTES['/api/threadings/'], guide: [] };
const TABLES = { knot: { ...kit, everyday: true, thread: '#524d46' }, keeping: kit };
const RING = ['tooth', 'bit', 'feather', 'grass'];
/** The open thread: its two loose ends hang apart, the first and last points of the path are not the same place. */
function endsHang(d) {
  const pts = [...d.matchAll(/[MQ]?(-?[\d.]+) (-?[\d.]+)/g)].map((m) => [Number(m[1]), Number(m[2])]);
  const [a, b] = [pts[0], pts[pts.length - 1]];
  return Math.hypot(a[0] - b[0], a[1] - b[1]) > 10;
}
/** Every stretch's control point lies on the side of its chord away from the ring's middle (the cord is 150 wide). */
function outward(d) {
  const pts = [...d.matchAll(/[MQ]?(-?[\d.]+) (-?[\d.]+)/g)].map((m) => [Number(m[1]), Number(m[2])]);
  return pts.length > 1 && pts.slice(0, -1).filter((_, i) => i % 2 === 0).every(([ax, ay], k) => {
    const [cx, cy] = pts[2 * k + 1];
    const [bx, by] = pts[2 * k + 2];
    const [mx, my] = [(ax + bx) / 2, (ay + by) / 2];
    return (cx - mx) * (mx - 75) + (cy - my) * (my - 75) > 0;
  });
}
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };

async function frame(name, width, height, tie) {
  const page = await browser.newPage({ viewport: { width, height } });
  const asked = [];
  page.on('request', (r) => { if (/\/assets\/rings\/(cord|arc|socket)/.test(r.url())) asked.push(new URL(r.url()).pathname); });
  await stub(page, screen);
  await page.route('**/api/threadings/**', (route) => route.fulfill({ json: TABLES[name] }));
  await reach(page, screen);
  if (tie) {
    for (const [at, charm] of RING.entries()) {
      await page.click(`[data-key="charm-${charm}"]`);
      await page.click(`[data-key="place-${at}"]`);
    }
  }
  await settle(page);
  const got = await page.evaluate(() => ({
    thread: getComputedStyle(document.querySelector('.th-ring .thread') ?? document.body).stroke,
    sockets: document.querySelectorAll('.th-ring .sk').length,
    bare: document.querySelectorAll('.th-ring .knot-bare').length,
    held: document.querySelectorAll('.th-ring .knot-held').length,
    path: document.querySelector('.th-ring .thread')?.getAttribute('d') ?? '',
    amber: [...document.querySelectorAll('.th-ring svg *')].filter((n) => /232, 168, 78/.test(getComputedStyle(n).stroke)).length,
  }));
  if (process.env.SHOTS !== undefined) {
    mkdirSync(process.env.SHOTS, { recursive: true });
    await page.screenshot({ path: `${process.env.SHOTS}/knot-look-${name}-${tie ? 'tied' : 'cold'}-${width}.png` });
  }
  await page.close();
  got.cord = asked.some((u) => u.endsWith('/rings/cord.png'));
  got.spans = got.path.split(/(?=[MQ])/).map((c) => c[0]).join('');
  return got;
}

for (const [width, height] of [[1280, 800], [390, 844]]) {
  const cold = await frame('knot', width, height, false);
  check(`${width}px cold knot: thread in the case's colour, four bare places (${JSON.stringify(cold)})`,
    cold.thread === 'rgb(82, 77, 70)' && cold.bare === 4 && cold.held === 0 && cold.cord === false && cold.sockets === 0 && cold.amber === 0 && cold.spans === 'MQQQQQ' && outward(cold.path) && endsHang(cold.path));
  const tied = await frame('knot', width, height, true);
  check(`${width}px the same case draws the same thread twice`, tied.path === cold.path);
  check(`${width}px tied knot: four knots held, no cord circle, no amber (${JSON.stringify(tied)})`,
    tied.held === 4 && tied.bare === 0 && tied.cord === false && tied.sockets === 0 && tied.amber === 0);
  const keeping = await frame('keeping', width, height, true);
  check(`${width}px night keeping: the cut cord (asked for: a missing art file drops its img) and round sockets (${JSON.stringify(keeping)})`, keeping.cord && keeping.sockets === 4 && keeping.held === 0);
}
await browser.close();
for (const l of lines) console.log(l);
process.exit(ok ? 0 : 1);
