// A greyed back-room card keeps the card layout and its reason stays readable (#974): every dimmed work slip and Stay up
// draws its title, stacks its lines in one column, and its reason line meets 4.5:1 against what the card sits on (WCAG AA).
// Contrast is measured from pixels: the card's own fill and the room behind it are read with the text hidden, then the text
// colour is blended through the card's opacity. The page is the built bundle with its API stubbed from captured fixtures.
// A planted row layout must be caught. Usage: npm run build && node render/greyed-slip.mjs
import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';
import { chromium } from 'playwright-core';

const fixture = (path) => JSON.parse(readFileSync(path, 'utf8'));
const dim = { workable: false, refused: 'not_enough_hours', spent_by: null };
const state = fixture('test/backroom/fixtures/night_at_wat.json');
state.release_work = [...fixture('test/unthreading/fixtures/release_night.json').release_work];
state.call_work = fixture('test/bottle/fixtures/call_night.json').call_work;
state.forget_work = fixture('test/forgetting/fixtures/forget_night.json').forget_work;
state.night_taken_by = 'releasing';
for (const key of ['night_work', 'release_work', 'call_work', 'forget_work']) state[key] = state[key].map((w) => ({ ...w, ...dim }));
state.stay_up = { ...state.stay_up, ...dim, refused: 'already_asleep', spent_by: 'releasing' };
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const bodies = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': state, '/api/me': { account: true } };
const CARDS = '.counter.back .work-slip[aria-disabled="true"], .counter.back .stay-up[aria-disabled="true"]';

const channel = (c) => { const v = c / 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const luminance = ([r, g, b]) => 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
export const contrast = (a, b) => { const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05); };

/** The RGB of the one pixel at (x, y), from a 1x1 PNG (its filter byte cannot change a lone pixel). */
async function pixel(page, x, y) {
  const png = await page.screenshot({ clip: { x: Math.floor(x), y: Math.floor(y), width: 1, height: 1 } });
  let at = 8;
  const idat = [];
  while (at < png.length) {
    const len = png.readUInt32BE(at);
    const type = png.toString('latin1', at + 4, at + 8);
    if (type === 'IDAT') idat.push(png.subarray(at + 8, at + 8 + len));
    at += 12 + len;
  }
  const raw = inflateSync(Buffer.concat(idat));
  return [raw[1], raw[2], raw[3]];
}

/** Runs in the page: each dimmed card's boxes, its text colour and the opacity it and its parents draw with. */
function measure(selector) {
  const box = (e) => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right, width: r.width, height: r.height }; };
  return [...document.querySelectorAll(selector)].map((card) => {
    const why = card.querySelector('.why');
    let opacity = 1;
    for (let e = why; e !== null; e = e.parentElement) opacity *= Number(getComputedStyle(e).opacity);
    return { name: card.dataset.action + (card.dataset.name ?? ''), card: box(card), title: card.querySelector('b') === null ? null : box(card.querySelector('b')),
      kids: [...card.children].map(box), why: why === null ? null : { box: box(why), color: getComputedStyle(why).color, opacity } };
  });
}

/** The reasons a dimmed card breaks the rule, empty when it keeps it. */
export function problems(cards) {
  if (cards.length < 4) return [`only ${cards.length} dimmed cards drawn`];
  return cards.flatMap((c) => {
    const out = [];
    if (c.title === null || c.title.width < 1 || c.title.height < 1) out.push(`${c.name}: no visible title`);
    const stacked = c.kids.every((k, i) => i === 0 || k.top >= c.kids[i - 1].bottom - 1);
    if (!stacked) out.push(`${c.name}: its lines run side by side, not in one column`);
    if (c.why === null) out.push(`${c.name}: no reason line`);
    return out;
  });
}

async function frame(browser, plant) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.route('**/*', (route) => {
    const pathname = new URL(route.request().url()).pathname.replace(/^\/api\/saves\/\d+\//, '/api/saves/1/');
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname in bodies) return route.fulfill({ json: bodies[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.click('[data-action="to_back_room"]');
  await page.waitForSelector('.counter.back .work-slip', { state: 'attached', timeout: 5000 });
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  if (process.env.SHOTS !== undefined) await page.screenshot({ path: `${process.env.SHOTS}/greyed-slip${plant === undefined ? '' : '-planted'}.png` });
  return page;
}

/** The ratio of each card's reason line against its fill, by pixels read with the card's text hidden. */
async function ratios(page, cards) {
  await page.addStyleTag({ content: `:is(${CARDS}), :is(${CARDS}) * { color: transparent !important; }` });
  const out = [];
  for (const c of cards) {
    const box = await page.evaluate(({ sel, i }) => { const e = document.querySelectorAll(sel)[i]; e.scrollIntoView({ block: 'center' }); const r = e.getBoundingClientRect(); return [r.left, r.top + r.height / 2]; }, { sel: CARDS, i: out.length });
    const at = [box[0] + 8, box[1]];
    const fill = await pixel(page, ...at);
    await page.addStyleTag({ content: `${CARDS} { visibility: hidden !important; }` });
    const under = await pixel(page, ...at);
    await page.evaluate(() => [...document.querySelectorAll('style')].at(-1).remove());
    const text = c.why.color.match(/[\d.]+/g).slice(0, 3).map(Number);
    const seen = text.map((v, i) => v * c.why.opacity + under[i] * (1 - c.why.opacity));
    out.push({ name: c.name, ratio: contrast(seen, fill), fill, under });
  }
  return out;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
const page = await frame(browser);
const cards = await page.evaluate(measure, CARDS);
const found = problems(cards);
lines.push(`${cards.length} dimmed cards, layout: ${found.length === 0 ? 'ok' : found.join('; ')}`);
ok &&= found.length === 0;
for (const r of await ratios(page, cards.filter((c) => c.why !== null))) {
  const good = r.ratio >= 4.5;
  lines.push(`${r.name}: reason line ${r.ratio.toFixed(2)}:1 ${good ? 'ok' : 'FAIL (needs 4.5)'}`);
  ok &&= good;
}
await page.close();
const planted = await frame(browser, '.work-slip { display: flex !important; flex-direction: row !important; }');
const caught = problems(await planted.evaluate(measure, CARDS));
lines.push(`plant "a work slip laid out as a row": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
ok &&= caught.length > 0;
await browser.close();
console.log(lines.join('\n'));
process.exit(ok ? 0 : 1);
