// A real-browser check that moving between two scene lines whose pictures are both outside the room (the window, the
// step, the front) never draws a frame of the room in between: every frame from the tap until the next picture settles
// shows an outdoor picture at full strength. It walks every scene in scenes.json with such a line, line by line through
// "Go on", and from each scene's last line into the next scene's first, which is a fresh state from the server and a
// whole redraw of the counter. The page is the built bundle with its API stubbed in the browser, each scene a state
// cloned from the captured day-7 walk with its lines' picture fields taken from lines.json, so it needs no server and
// no bought art. A planted fade on every pane must be caught.
// Usage: npm run build && node render/scene-moves.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const DATA = '../gotobeds_app/content/data/';
const walk = JSON.parse(readFileSync('test/counter/fixtures/walk_scene.json', 'utf8'));
const lines = new Map(JSON.parse(readFileSync(DATA + 'lines.json', 'utf8')).map((l) => [l.id, l]));
const OUTDOOR = ['window', 'step', 'front'];
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 9, summary: null };

const outdoor = (line) => OUTDOOR.includes(line.backdrop ?? null);
const scenes = JSON.parse(readFileSync(DATA + 'scenes.json', 'utf8'))
  .map((s) => ({ id: s.id, lines: s.lines.map((id) => lines.get(id)) }))
  .filter((s) => s.lines.some(outdoor));

/** A scene's state: the walk's, its beat the scene and its lines the scene's, each saying its own id so the slip shows
 * which line is up. */
function stateFor(scene) {
  const state = structuredClone(walk);
  const template = walk.counter.lines[0];
  state.counter.beat = scene.id;
  state.counter.lines = scene.lines.map((line) => ({
    ...structuredClone(template), id: line.id, backdrop: line.backdrop ?? null, figures: line.figures ?? [], light: line.light ?? null,
    spans: [{ ...template.spans[0], text: line.id, cue: null, points_at: [] }],
  }));
  return state;
}

async function stub(page, states) {
  let next = 1;
  const bodies = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': states[0], '/api/me': { account: true } };
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname === `/api/saves/${walk.save_id}/commands`) {
      const state = states[next++] ?? states.at(-1);
      const place = { after: state.commands, said: [], passed: [], index: 0, pages: false, note: null };
      return route.fulfill({ json: { state, said: [], passed: [], place, meets: null } });
    }
    if (pathname in bodies) return route.fulfill({ json: bodies[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

/** Runs in the page: on every frame, records the outdoor picture shown at full strength over the whole room (the wall and
 * the counter top, beside the ledger), or "room" when there is none. */
function record(outdoorNames) {
  const frames = (window.__frames = []);
  const strength = (node) => {
    let o = 1;
    for (let n = node; n instanceof Element; n = n.parentElement) o *= Number(getComputedStyle(n).opacity);
    return o;
  };
  const covers = (pane) => {
    const r = pane.getBoundingClientRect();
    const [wall, top] = ['.band-top', '.surface'].map((s) => pane.parentElement.querySelector(`:scope > ${s}`).getBoundingClientRect());
    const room = { left: Math.min(wall.left, top.left), top: Math.min(wall.top, top.top), right: Math.max(wall.right, top.right), bottom: Math.max(wall.bottom, top.bottom) };
    return ['left', 'top', 'right', 'bottom'].every((k) => Math.abs(r[k] - room[k]) < 2);
  };
  const frame = () => {
    const pane = document.querySelector('.counter > .scene-pane');
    const name = pane?.dataset.backdrop ?? null;
    const shown = pane !== null && getComputedStyle(pane).display !== 'none' && outdoorNames.includes(name) && strength(pane) > 0.99
      && covers(pane);
    frames.push(shown ? name : 'room');
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

/** Until the pane's fade, if any, has played out. */
function settled(page) {
  return page.waitForFunction(() => {
    const pane = document.querySelector('.counter > .scene-pane');
    return pane === null || pane.getAnimations().every((a) => a.playState !== 'running');
  }, null, { timeout: 3000 });
}

/** Taps "Go on" and waits for `id`'s line. When `watch`, the picture before it has settled first and the new one
 * settles after, and the frames drawn between are returned. */
async function move(page, id, watch) {
  if (watch) await settled(page);
  const mark = await page.evaluate(() => window.__frames.length);
  await page.click('.slip .go');
  await page.waitForFunction((want) => document.querySelector('.slip')?.textContent?.includes(want), id, { timeout: 3000 });
  if (!watch) return [];
  await settled(page);
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  return page.evaluate((from) => window.__frames.slice(from), mark);
}

/** Every move between two outdoor lines that drew the room; stops at the first under a plant. */
async function walkAll(browser, plant) {
  const states = scenes.map(stateFor);
  const path = scenes.flatMap((s) => s.lines);
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await stub(page, states);
  await page.addInitScript(record, OUTDOOR);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.counter .slip .go');
  if (plant) await page.addStyleTag({ content: plant });
  const found = [];
  for (let i = 1; i < path.length; i += 1) {
    const [before, after] = [path[i - 1], path[i]];
    const frames = await move(page, after.id, outdoor(before) && outdoor(after));
    if (frames.includes('room')) {
      found.push(`${before.id} -> ${after.id}: ${frames.filter((f) => f === 'room').length} of ${frames.length} frames show the room`);
      if (plant) break;
    }
  }
  await page.close();
  return found;
}

const PLANT = '.counter > .scene-pane { animation: scene-in .6s ease both !important; }';
const t0 = Date.now();
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const real = await walkAll(browser);
console.log(`${scenes.length} scenes: ${real.length === 0 ? 'ok' : real.join('; ')}`);
const caught = (await walkAll(browser, PLANT)).length > 0;
console.log(`plant "every pane fades in": ${caught ? 'caught' : 'MISSED'}`);
await browser.close();
console.log(`${((Date.now() - t0) / 1000).toFixed(1)} s`);
process.exit(real.length > 0 || !caught ? 1 : 0);
