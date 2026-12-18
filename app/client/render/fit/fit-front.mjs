// The screens render/fit/fit.mjs adds to render/screens.mjs: the talk slip holding the content's longest lines, the lane and
// the sheets laid over it (Settings, its credits, the saves, another device; the save is Everyone else's end card day, the
// longest date and title together), and the opening's naming page and its last line. Each names the taps that reach it.
import { readFileSync } from 'node:fs';
import { SCREENS } from '../screens.mjs';

const load = (path) => JSON.parse(readFileSync(`test/${path}.json`, 'utf8'));
const opening = load('counter/fixtures/bryony_state');
const named = load('opening/fixtures/named_result');
const SUMMARY = { day: 408, weekday: 'friday', day_of_month: 12, month: 3, feast: null, village_names: [], ended: 'Everyone else is all right' };
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: SUMMARY };
const PAGE = '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>';

/** Serves the page, one save in the opening and the named result for any command. */
export async function frontStub(page) {
  const json = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': opening, '/api/me': { account: true } };
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: PAGE });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname.endsWith('/commands')) return route.fulfill({ json: named });
    if (pathname in json) return route.fulfill({ json: json[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

const lane = async (page) => { await page.goto('http://gb.test/'); await page.waitForSelector('[data-plate="door"]'); await page.waitForTimeout(100); };
const sheet = (plate, then) => async (page) => {
  await lane(page);
  await page.click(`[data-plate="${plate}"]`);
  await page.waitForSelector('.lane-sheet-layer:not([hidden])');
  if (then !== undefined) { await page.click(then); }
  await page.waitForTimeout(100);
};

export const FRONT = [
  { name: 'the lane', front: lane },
  { name: 'Settings', front: sheet('settings') },
  { name: 'Settings, credits', front: sheet('settings', '.to-credits') },
  { name: 'saves', front: sheet('saves') },
  { name: 'another device', front: sheet('device') },
];

async function naming(page) {
  await lane(page);
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.opening .field');
}

export const OPENING = [
  { name: 'opening, naming the shop', front: naming },
  { name: 'opening, its last line', front: async (page) => {
    await naming(page);
    await page.fill('.opening .field', 'Ysolde');
    await page.click('.opening .sign');
    for (let i = 0; i < opening.opening.lines.length - 1; i++) {
      await page.waitForSelector('.opening-page .go');
      await page.click('.opening-page .go');
    }
    await page.waitForSelector('.opening-page .open');
  } },
];

/** The longest line the content has a visitor say, and the longest the shop narrates, put in a drawn talk slip. */
const LINES = JSON.parse(readFileSync('../gotobeds_app/content/data/lines.json', 'utf8'))
  .map((l) => ({ shop: l.speaker === 'shop', text: l.text ?? l.spans.map((s) => s.text).join('') }));
const longest = (shop) => LINES.filter((l) => l.shop === shop).reduce((a, b) => (b.text.length > a.text.length ? b : a)).text;
const inSlip = (name, on, shop) => ({ ...SCREENS.find((s) => s.name === on), name, after: [([text, narration]) => {
  const slip = document.querySelector('.slip');
  slip.classList.toggle('narration', narration);
  if (narration) slip.querySelector('.who')?.remove();
  slip.querySelector('.line').textContent = text;
}, [longest(shop), shop]] });

export const SLIPS = [
  inSlip('the longest line said', 'first visit, mid-lines', false),
  inSlip('the longest line narrated', 'first visit, mid-lines', true),
  inSlip('the longest line said, with choices', 'diagnosis decision', false),
];
