// The picking afternoon's counter (#828): the slip says what the server's prompt says (not the cart's line), Supplies glows, the
// routes are cards each naming the plants in season, and the card's button is the same Choose as a route's source command.
// One planted case (the server's prompt withdrawn) must fail the slip check; it stops at that catch.
// Usage: npm run build && node render/cart/picking.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const picking = SCREENS.find((s) => s.name === 'supplies, picking');
const stateJson = JSON.parse(readFileSync(`test/${picking.state}.json`, 'utf8'));
const PROMPT = stateJson.route_prompt.spans.map((s) => s.text).join('');
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };

const browser = await chromium.launch({ executablePath: process.env.CHROME });

/** The counter on the picking afternoon, its state's `route_prompt` replaced by `prompt` when given. */
async function open(prompt) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  await stub(page, picking);
  if (prompt !== undefined) {
    await page.route('**/api/saves/1/state', (route) => route.fulfill({ json: { ...stateJson, route_prompt: prompt, opening: null, you: { ...stateJson.you, name: 'Ysolde', gender: 'she' } } }));
  }
  await reach(page, { ...picking, steps: [] });
  return page;
}

const page = await open();
const slip = await page.locator('.slip').innerText();
check('the slip says the server\'s prompt', slip.includes(PROMPT));
check('and not the cart\'s line', !slip.includes('cart is in'));
await page.locator('[data-action="open_supplies"]').click();
await settle(page);
const cards = await page.locator('.source-card').evaluateAll((cs) => cs.map((c) => c.innerText));
check(`four cards: three routes, then the herb bed (${cards.length})`, cards.length === 4);
const routes = cards.slice(0, 3);
check('each route card names its plants and its hours', routes.every((c) => /Brings[\s\S]*Takes\s*4 h/.test(c)) && /Willow bark/.test(routes[0]) && /Peppermint/.test(routes[1]) && /Sundew/.test(routes[2]));
check('the holt card carries none of the drove plants', !/Peppermint/.test(routes[0]));
const words = await page.locator('[data-action="bring_in"]').allTextContents();
check(`each route says Choose and the herb bed Do it: ${JSON.stringify(words)}`, words.length === 4 && words[3] === 'Do it' && words.slice(0, 3).every((w) => w === 'Choose'));
await page.close();

const planted = await open(null);
check('planted: with the prompt withdrawn the slip check fails', !(await planted.locator('.slip').innerText()).includes(PROMPT));
await planted.close();

await browser.close();
console.log(lines.join('\n'));
if (!ok) process.exit(1);
