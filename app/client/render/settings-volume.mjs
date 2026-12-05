// A real-browser check of the Settings volume sliders (docs/decisions/presentation.md, "Sound is presentation"): four
// labelled range inputs, each with a readout a screen reader gets as its value text, usable by keyboard and by touch,
// that keep the sheet in place while moving and fit the sheet at a phone's size and a desk's. A browser that is not the
// one the sound runs in cannot hear it, so what the sliders do to the sound is tested in test/sound/volume.test.ts;
// this holds the screen. API and art are stubbed, as in front-motion.mjs. Usage: npm run build && node
// render/settings-volume.mjs
import { chromium } from 'playwright-core';

const JSON_BODIES = { '/api/saves': { saves: [], max_saves: 3 }, '/api/me': { account: false } };
const LABELS = ['Overall volume', 'Music', 'Room sounds', 'Effects'];

async function open(browser, viewport, hasTouch, stored) {
  const ctx = await browser.newContext({ viewport, hasTouch });
  if (stored !== null) await ctx.addInitScript((value) => localStorage.setItem('gotobeds.prefs', value), stored);
  const page = await ctx.newPage();
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname in JSON_BODIES) return route.fulfill({ json: JSON_BODIES[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('http://front.test/');
  await page.getByRole('button', { name: 'Settings' }).click();
  await page.getByRole('dialog').waitFor();
  return page;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const failures = [];
const fail = (m) => failures.push(m);

// an old stored "quiet" shows at its slider position
const desk = await open(browser, { width: 1366, height: 768 }, false, '{"volume":"quiet"}');
const sliders = desk.getByRole('slider');
if ((await sliders.count()) !== LABELS.length) fail(`${await sliders.count()} sliders, wanted ${LABELS.length}: the check would pass on none`);
for (const [i, name] of LABELS.entries()) {
  const s = desk.getByRole('slider', { name, exact: true });
  if ((await s.count()) !== 1) { fail(`no slider named "${name}"`); continue; }
  const [min, max] = [await s.getAttribute('min'), await s.getAttribute('max')];
  if (min !== '0' || max !== '100') fail(`${name}: range ${min} to ${max}`);
  const box = await s.boundingBox();
  if (box === null || box.height < 32) fail(`${name}: too short to touch (${box?.height})`);
  if (i > 0 && (await s.inputValue()) !== '100') fail(`${name}: starts at ${await s.inputValue()}, wanted full`);
}
const overall = desk.getByRole('slider', { name: 'Overall volume', exact: true });
if ((await overall.inputValue()) !== '60') fail(`an old "quiet" shows at ${await overall.inputValue()}, wanted 60`);
if ((await overall.getAttribute('aria-valuetext')) !== '60%') fail(`value text is ${await overall.getAttribute('aria-valuetext')}`);

// the keyboard moves it, the readout and value text follow, and the sheet is not redrawn under it
const music = desk.getByRole('slider', { name: 'Music', exact: true });
await music.focus();
await desk.evaluate(() => { document.querySelector('.set-music').dataset.mark = 'same'; });
await desk.keyboard.press('ArrowLeft');
await desk.keyboard.press('Home');
const kept = await desk.evaluate(() => ({ mark: document.querySelector('.set-music')?.dataset.mark, focused: document.activeElement?.className }));
if (kept.mark !== 'same' || kept.focused !== 'set-music') fail(`dragging redrew the sheet or lost focus: ${JSON.stringify(kept)}`);
if ((await music.inputValue()) !== '0') fail(`Home left the music at ${await music.inputValue()}`);
if ((await music.getAttribute('aria-valuetext')) !== 'Off') fail(`at 0 the value text is ${await music.getAttribute('aria-valuetext')}, wanted Off`);
const stored = await desk.evaluate(() => JSON.parse(localStorage.getItem('gotobeds.prefs')));
if (stored.music !== 0 || stored.volume !== 60) fail(`stored ${JSON.stringify(stored)}: music 0 and the old quiet carried over as 60`);
await desk.close();

// a phone: sliders fit the sheet's width and a finger can move one
const phone = await open(browser, { width: 390, height: 844 }, true, null);
const psheet = await phone.getByRole('dialog').boundingBox();
for (const name of LABELS) {
  const box = await phone.getByRole('slider', { name, exact: true }).boundingBox();
  if (box === null || box.x < psheet.x || box.x + box.width > psheet.x + psheet.width + 1) fail(`${name}: outside the sheet on a phone`);
}
const fx = phone.getByRole('slider', { name: 'Effects', exact: true });
const box = await fx.boundingBox();
await phone.touchscreen.tap(box.x + box.width * 0.25, box.y + box.height / 2);
const tapped = Number(await fx.inputValue());
if (!(tapped > 10 && tapped < 40)) fail(`a tap a quarter of the way in set effects to ${tapped}`);
await browser.close();
console.log(failures.length === 0 ? 'ok settings-volume sliders=4' : failures.join('\n'));
if (failures.length > 0) process.exit(1);
