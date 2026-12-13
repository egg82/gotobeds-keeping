// What the place checks share (render/resume.mjs, render/reload.mjs): the API stubbed from captured fixtures, keeping the
// save's place as the server does (the last write for the log length wins, a command's result brings its own), and
// reading what the page draws. `keeps` says what of the place the stub serves back: 'all', 'no-walk' (an open
// walk-through is served without what it is drawn from), 'reading' (the screens are dropped, as before the place held
// them) or 'nothing' (always the start of the beat, as before places were kept). A walk-through on top is served, as
// the server does, with the save as it stood before the commit: the screen's starting state.
import { ROUTES, resultOf, startState } from './screens.mjs';

const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const PAGE = '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>';
const named = (state) => ({ ...state, you: { ...state.you, name: 'Ysolde', gender: 'she' }, opening: null });
const startOf = (state) => ({ after: state.commands, said: [], passed: [], index: 0, pages: false, note: null, screens: [] });

/** The API for one screen: its state and the place, both moved on by a command and the place by the page's writes. A
 * screen's `state` is used as it is when `raw` (the opening's), else named. */
export async function stub(page, screen, keeps = 'all') {
  let state = screen.raw ? screen.raw : startState(screen);
  let place = startOf(state);
  const result = resultOf(screen);
  const json = { ...ROUTES, '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/me': { account: true } };
  const before = state;
  const walk = () => (keeps !== 'all' || !place.screens.at(-1)?.walked ? null
    : { state: before, unthreading: place.screens.at(-1).screen === 'unthreading' ? ROUTES['/api/saves/1/unthreadings/'] : null });
  const served = () => ({ ...(keeps === 'nothing' ? startOf(state) : keeps === 'reading' ? { ...place, screens: [] } : place), walk: walk() });
  await page.route('**/*', (route) => {
    const request = route.request();
    const pathname = new URL(request.url()).pathname.replace(/^\/api\/saves\/\d+\//, '/api/saves/1/');
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: PAGE });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname === '/api/saves/1/state') return route.fulfill({ json: state });
    if (pathname === '/api/saves/1/place' && request.method() === 'GET') return route.fulfill({ json: served() });
    if (pathname === '/api/saves/1/place') {
      const body = request.postDataJSON();
      if (body.after === place.after) place = { ...place, index: body.index, pages: body.pages, screens: body.screens };
      return route.fulfill({ status: 204, body: '' });
    }
    if (pathname === '/api/saves/1/commands' && result !== null) {
      // a raw state keeps its own opening: the captured result comes from a later save of its account, whose may be skipped
      [state, place] = [screen.raw ? { ...result.state, opening: screen.raw.opening } : named(result.state), result.place];
      return route.fulfill({ json: result });
    }
    if (pathname in json) return route.fulfill({ json: json[pathname] });
    const prefix = Object.keys(ROUTES).find((p) => p.endsWith('/') && pathname.startsWith(p));
    if (prefix !== undefined) return route.fulfill({ json: ROUTES[prefix] });
    return route.fulfill({ status: 404, body: '' });
  });
}

/** What the page shows: each layer not hidden, its words, its controls (pressed or not), the face drawn and what is
 * typed in its fields. */
export const drawn = (page) => page.evaluate(() => [...document.querySelectorAll('#game > .layer')].filter((l) => !l.hidden).map((l) => [
  l.innerText.replace(/\s+/g, ' ').trim(),
  [...l.querySelectorAll('[data-action]')].map((a) => `${a.dataset.action}${a.getAttribute('aria-disabled') ? '-' : ''}`).join(' '),
  [...l.querySelectorAll('.portrait [role="img"]')].map((f) => f.getAttribute('aria-label')).join(' '),
  [...l.querySelectorAll('[aria-pressed="true"], input:checked, [aria-label]')]
    .map((e) => `${e.getAttribute('aria-label') ?? e.closest('label')?.textContent ?? ''}${e.matches('[aria-pressed="true"], input:checked') ? '*' : ''}`).join(';'),
  [...l.querySelectorAll('input:not([type="radio"])')].map((e) => e.value).join(';'),
].join(' | ')).join('\n'));

export const settle = (page) => page.waitForTimeout(80);

/** In by the door, to the counter, or to the screen a reload lays over it: a covering screen takes the counter out of the
 * page, so what is waited for is the front's lane gone and the top layer drawn. */
export async function enter(page) {
  await page.click('[data-plate="door"]');
  await page.waitForFunction(() => document.querySelector('.lane-layer') === null && document.querySelector('#game > .layer:last-child > *') !== null);
  await page.waitForTimeout(250);
}

/** Taps through a screen's steps: read the talk to its end, wait for a control, or tap one by its action. */
export async function reach(page, steps) {
  for (const step of steps) {
    if (step.do === 'read') {
      const more = () => page.evaluate(() => [...document.querySelectorAll('.slip .pips i')].some((p) => !p.classList.contains('on')));
      for (let i = 0; i < 40 && (await more()); i++) {
        await page.click('[data-action="go_on"]');
        await settle(page);
      }
    } else if (step.do === 'walk') {
      for (let i = 0; i < 60 && (await page.locator('.done [data-action="back_to_room"]').count()) === 0; i++) {
        await page.locator('.target:not([aria-disabled]):visible').first().click({ timeout: 5000 });
        await settle(page);
      }
    } else if (step.do === 'wait') await page.waitForSelector(step.for);
    else { await page.locator(`#game > .layer:not([hidden]) [data-action="${step.action}"]${step.fill === undefined ? '' : `[data-fill*='${step.fill}']`}`).last().click(); await settle(page); }
  }
}
