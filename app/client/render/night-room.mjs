// A real-browser check that the counter and the back room look like night during the night slot and not otherwise
// (docs/decisions/presentation.md, "The room is darker at night"): by computed style on the room's wall, planks and counter
// edge, never by looking at a picture. The snow and rain behind the glass are drawn outside the night's filter, so their
// night colours must be what that filter leaves of the day's. At night the wall, the window frame and the view behind the glass are darker than the same room by day (the product of its grade's
// brightness steps) and the planks carry the lamp's light as a gradient; by day the planks carry none. The page is the
// built bundle with its API stubbed from captured fixtures, so it needs no server and no bought art. A planted rule that
// undoes the night's grade must be caught. Usage: npm run build && node render/night-room.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const fixture = (path) => { const d = JSON.parse(readFileSync(`test/${path}.json`, 'utf8')); return d.state ?? d; };
const ROOMS = [
  { name: 'counter', day: 'counter/fixtures/empty_counter', night: 'counter/fixtures/night_empty_counter', back: false },
  { name: 'back room', day: 'backroom/fixtures/night_at_wat', night: 'backroom/fixtures/night_at_wat', back: true },
];
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const PAGE = '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>';

/** Runs in the page: how bright each part of the room's art is left, and whether the planks carry a light. */
function measure(back) {
  const style = (sel) => getComputedStyle(document.querySelector(sel), '::before');
  const brightness = (sel) => [...style(sel).filter.matchAll(/brightness\(([\d.]+)\)/g)].reduce((p, m) => p * Number(m[1]), 1);
  const bright = (e) => [...getComputedStyle(e).filter.matchAll(/brightness\(([\d.]+)\)/g)].reduce((p, m) => p * Number(m[1]), 1);
  const falling = (kind) => {
    const view = document.querySelector(`${room} .win .view`);
    const flake = Object.assign(document.createElement('canvas'), { className: `fall ${kind}` });
    view.append(flake);
    const drawn = getComputedStyle(flake).color;
    flake.remove();
    const ctx = document.createElement('canvas').getContext('2d');
    const paint = (colour, filter) => { ctx.filter = filter; ctx.fillStyle = colour; ctx.fillRect(0, 0, 9, 9); return [...ctx.getImageData(4, 4, 1, 1).data]; };
    const token = getComputedStyle(view).getPropertyValue(kind === 'snow' ? '--g8' : '--g6');
    return { kind, drawn: paint(drawn, 'none'), graded: paint(token, getComputedStyle(document.querySelector(`${room} .win .behind`)).filter) };
  };
  const room = back ? '.counter.back' : '.counter:not(.back)';
  return {
    slot: document.querySelector(room).dataset.slot,
    wall: brightness(`${room} .wall`),
    edge: brightness(`${room} .front`),
    frame: bright(document.querySelector(`${room} .win .frame`)),
    view: bright(document.querySelector(`${room} .win .behind`)),
    falling: ['snow', 'rain'].map(falling),
    lit: style(`${room} .planks`).backgroundImage.includes('radial-gradient'),
  };
}

/** `asDay` re-marks a back room's slot as the morning: its door is shut by day, so the same room is read both ways. */
async function drawn(browser, state, back, size, plant, asDay = false) {
  const page = await browser.newPage({ viewport: { width: size, height: 720 } });
  const json = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/me': { account: true }, '/api/saves/1/state': state };
  await page.route('**/*', (route) => {
    const pathname = new URL(route.request().url()).pathname.replace(/^\/api\/saves\/\d+\//, '/api/saves/1/');
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: PAGE });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname in json) return route.fulfill({ json: json[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  if (back) await page.click('[data-action="to_back_room"]');
  await page.waitForSelector(back ? '.counter.back .keepings' : '.counter');
  if (asDay) await page.evaluate(() => { document.querySelector('.counter.back').dataset.slot = 'morning'; });
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  const got = await page.evaluate(measure, back);
  await page.close();
  return got;
}

/** The reasons `night` does not look later than `day`, empty when it does. */
export function problems(day, night) {
  if (night.slot !== 'night' || day.slot === 'night') return [`the rooms carry slots ${day.slot} and ${night.slot}`];
  return [
    ...(night.wall < day.wall * 0.8 ? [] : [`the wall is not darker at night (${night.wall.toFixed(2)} against ${day.wall.toFixed(2)})`]),
    ...(night.edge < day.edge * 0.8 ? [] : ['the counter edge is not darker at night']),
    ...(night.frame < day.frame * 0.8 ? [] : ['the window frame is not darker at night']),
    ...(night.view < day.view * 0.8 ? [] : ['the view behind the glass is not darker at night']),
    ...[...day.falling, ...night.falling].filter((f) => f.drawn.some((v, i) => Math.abs(v - f.graded[i]) > 1))
      .map((f) => `the ${f.kind} is drawn ${f.drawn.slice(0, 3)} where the view's grade makes it ${f.graded.slice(0, 3)}`),
    ...(night.lit && !day.lit ? [] : ['the lamp lights the planks by day, or not at night']),
  ];
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
for (const room of ROOMS) {
  for (const size of [390, 1280]) {
    const found = problems(await drawn(browser, fixture(room.day), room.back, size, undefined, room.back), await drawn(browser, fixture(room.night), room.back, size));
    lines.push(`${room.name} ${size}: ${found.length === 0 ? 'ok' : found.join('; ')}`);
    ok &&= found.length === 0;
  }
}
const PLANT = '.counter[data-slot="night"] .wall::before, .counter[data-slot="night"] .front::before, .counter[data-slot="night"] .planks::before { filter: none !important; background-image: none !important; } .counter[data-slot="night"] .win .frame, .counter[data-slot="night"] .win .behind { filter: none !important; }';
const cn = ROOMS[0];
const planted = problems(await drawn(browser, fixture(cn.day), false, 1280), await drawn(browser, fixture(cn.night), false, 1280, PLANT));
lines.push(`counter 1280, plant "a night with the day's grade and no lamp": ${planted.length > 0 ? 'caught' : 'MISSED'}`);
ok &&= planted.length > 0;
const DAY_SNOW = '.counter[data-slot="night"] .win .view .fall.snow { color: var(--g8) !important; }';
const white = problems(await drawn(browser, fixture(cn.day), false, 1280), await drawn(browser, fixture(cn.night), false, 1280, DAY_SNOW));
lines.push(`counter 1280, plant "the day's snow at night": ${white.length === 1 && white[0].startsWith('the snow') ? 'caught' : 'MISSED'}`);
ok &&= white.length === 1 && white[0].startsWith('the snow');
await browser.close();
console.log(lines.join('\n'));
process.exit(ok ? 0 : 1);
