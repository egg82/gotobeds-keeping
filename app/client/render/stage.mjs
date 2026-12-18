// A screen of render/screens.mjs put on a page: the built bundle with its API stubbed from captured fixtures and no art
// (ASSETS=<assets volume> draws the art), then the taps that reach it. Shared by the checks that walk every screen.
import { existsSync } from 'node:fs';
import { ROUTES, resultOf, startState } from './screens.mjs';

const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const PAGE = '<!doctype html><html lang="en"><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>';

/** Serves the page and the API for `screen`: its start state, and its result for any command. */
export async function stub(page, screen) {
  const json = { ...ROUTES, '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/me': { account: true }, '/api/saves/1/state': startState(screen),
    ...screen.routes,
    ...(screen.preview === undefined ? {} : { '/api/saves/1/end-slot-preview': screen.preview }),
    ...(screen.schedule === undefined ? {} : { '/api/saves/1/schedule': screen.schedule }) };
  const result = resultOf(screen);
  await page.route('**/*', (route) => {
    const pathname = new URL(route.request().url()).pathname.replace(/^\/api\/saves\/\d+\//, '/api/saves/1/');
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: PAGE });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    const art = process.env.ASSETS === undefined ? null : `${process.env.ASSETS}${pathname.slice('/assets'.length)}`;
    if (art !== null && pathname.startsWith('/assets/') && existsSync(art)) return route.fulfill({ path: art });
    if (pathname === '/api/saves/1/commands' && result !== null) return route.fulfill({ json: result });
    if (pathname in json) return route.fulfill({ json: json[pathname] });
    const prefix = Object.keys(ROUTES).find((p) => p.endsWith('/') && pathname.startsWith(p));
    if (prefix !== undefined) return route.fulfill({ json: ROUTES[prefix] });
    return route.fulfill({ status: 404, body: '' });
  });
}

export const settle = (page) => page.waitForTimeout(60);

/** Goes on through the talk until its last line: "Go on" tapped while lines remain. */
async function read(page) {
  for (let i = 0; i < 40; i++) {
    const more = await page.evaluate(() => [...document.querySelectorAll('.slip .pips i')].some((p) => !p.classList.contains('on')));
    if (!more) return;
    await page.click('[data-action="go_on"]');
    await settle(page);
  }
  throw new Error('the talk never reached its last line');
}

/** Taps a guided First's lit control until its walk-through ends on the way back. */
async function walk(page) {
  for (let i = 0; i < 60; i++) {
    if (await page.locator('.done [data-action="back_to_room"]').count() > 0) return;
    await page.locator('.target:not([aria-disabled]):visible').first().click({ timeout: 5000 });
    await settle(page);
  }
  throw new Error('the walk-through never ended');
}

/** Enters the save by the door and takes the screen's steps. */
export async function reach(page, screen) {
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.counter');
  await settle(page);
  for (const step of screen.steps) {
    if (step.do === 'read') await read(page);
    else if (step.do === 'walk') await walk(page);
    else if (step.do === 'wait') await page.waitForSelector(step.for);
    else { await page.locator(`[data-action="${step.action}"]${step.fill === undefined ? '' : `[data-fill*='${step.fill}']`}`).first().click(); await settle(page); }
  }
}
