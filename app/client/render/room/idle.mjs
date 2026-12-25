// A real-browser check of the shop at rest (docs/decisions/presentation.md, "One start press, and motion that comes to
// rest"), at the counter on a rainy morning: the page asks for no more frames than its pictures change, the candle and
// the stove still show every frame of their strips, the glow still breathes, the fog holds still, the rain falls again
// when a covering page closes, and the motion setting stops and starts all of it at once. That nothing endless runs by
// itself is held on every screen by actions.mjs (rest.mjs). Usage: npm run build && node render/room/idle.mjs
import { chromium } from 'playwright-core';
import { SCREENS, startState } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

/** Checks that fail today, by name; one that passes while held here fails the run. */
const HELD = ['frames asked for', 'fog', 'rain after a covering page'];
/** Fifteen a second for the rain and the glow, five for the candle's strip and under five for the stove's, and one over. */
const MOST_FRAMES = 26;

const resting = SCREENS.find((s) => s.name === 'resting, with a commission on the wall');
const screen = { ...resting, routes: { ...resting.routes, '/api/saves/1/state': { ...startState(resting), weather: 'rain' } } };

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
await page.addInitScript(() => {
  const real = window.requestAnimationFrame.bind(window);
  window.realFrame = real;
  window.framesAsked = 0;
  window.requestAnimationFrame = (f) => { window.framesAsked++; return real(f); };
});
await stub(page, screen);
await reach(page, screen);

/** What the room's moving pieces show over `ms`, looked at once a refresh. */
const watch = (ms) => page.evaluate(async (ms) => {
  const seen = { flame: new Set(), coals: new Set(), glow: new Set(), fog: new Set(), rain: new Set() };
  const style = (q) => getComputedStyle(document.querySelector(q));
  const ink = () => {
    const c = document.querySelector('.fall');
    if (c === null || c.width === 0 || style('.fall').visibility === 'hidden') return 'none';
    const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let sum = 0, any = false;
    for (let i = 3; i < d.length; i += 4) if (d[i] > 0) { any = true; sum = (sum * 31 + i) >>> 0; }
    return any ? String(sum) : 'none';
  };
  const asked = window.framesAsked, start = performance.now();
  while (performance.now() - start < ms) {
    seen.flame.add(style('.candle').backgroundPosition);
    seen.coals.add(style('.stove').backgroundPosition);
    seen.glow.add(style('.glow').opacity);
    seen.fog.add([...document.querySelectorAll('.win .fog')].map((f) => getComputedStyle(f).backgroundPosition).join());
    seen.rain.add(ink());
    await new Promise((r) => window.realFrame(r));
  }
  return { frames: ((window.framesAsked - asked) * 1000) / (performance.now() - start), ...Object.fromEntries(Object.entries(seen).map(([k, v]) => [k, [...v]])) };
}, ms);
const motion = (to) => page.evaluate((to) => {
  localStorage.setItem('gotobeds.prefs', JSON.stringify({ sound: 'off', motion: to }));
  document.documentElement.dataset.motion = to;
  document.dispatchEvent(new CustomEvent('gotobeds:prefs'));
}, to);

const moving = await watch(2500);
await motion('off');
const off = await watch(600);
await motion('on');
const on = await watch(600);
// What the stack does to a layer under a covering page (src/shell/stack.ts), without the redraw some pages ask for.
await page.evaluate(async () => {
  const layer = document.querySelector('.fall').closest('.layer'), root = layer.parentElement, above = layer.nextSibling;
  layer.remove();
  await new Promise((r) => setTimeout(r, 300));
  root.insertBefore(layer, above);
});
const back = await watch(600);
await browser.close();

const falls = (seen) => seen.rain.length > 3 && !seen.rain.includes('none');
const checks = {
  'frames asked for': [moving.frames > 5 && moving.frames <= MOST_FRAMES, `${moving.frames.toFixed(1)} a second, at most ${MOST_FRAMES}`],
  'candle and stove': [moving.flame.length === 3 && moving.coals.length === 4, `${moving.flame.length} of 3 frames, ${moving.coals.length} of 4`],
  glow: [moving.glow.length > 10 && moving.glow.every((o) => Number(o) >= 0.75 && Number(o) <= 1), `${moving.glow.length} strengths`],
  fog: [moving.fog.length === 1 && moving.fog[0] !== '', `${moving.fog.length} places`],
  rain: [falls(moving), `${moving.rain.length} pictures`],
  'rain after a covering page': [falls(back) && back.flame.length === 3, `${back.rain.length} rain pictures, ${back.flame.length} candle frames`],
  'motion off': [off.flame.length === 1 && off.coals.length === 1 && off.glow.length === 1 && off.rain.join() === 'none' && off.frames === 0,
    `${off.flame.length} candle, ${off.coals.length} stove, ${off.glow.length} glow, rain ${off.rain.join().slice(0, 30)}, ${off.frames.toFixed(1)} frames`],
  'motion on again': [on.rain.length > 3 && on.rain.lastIndexOf('none') <= 0 && on.flame.length === 3, `${on.rain.length} rain pictures, ${on.flame.length} candle frames`],
};
let ok = true;
for (const [name, [good, saw]] of Object.entries(checks)) {
  const held = HELD.includes(name);
  if (good === held) ok = false;
  console.log(`${name}: ${good ? (held ? 'PASSES while held, so take it off HELD' : 'ok') : held ? 'xfail' : 'FAILS'} (${saw})`);
}
process.exit(ok ? 0 : 1);
