// What the reload checks share (render/reload.mjs, render/reload-walk.mjs): reaching a case, changing it as a player
// leaves it, reloading and entering by the door, and reading what is drawn before and after (render/place-stub.mjs).
import { drawn, enter, reach, settle, stub } from './place-stub.mjs';

const DRAFTS = () => Object.keys(localStorage).filter((k) => k.startsWith('gotobeds.ledger.')).length;

/** One change: a click, the next pencil mark the surface allows (its guide's target first), signing, the next line,
 * typing a name in the ledger. */
async function change(page, step) {
  const live = '#game > .layer:not([hidden])';
  if (step.do === 'click') {
    const all = page.locator(`${live} ${step.at}`);
    await (step.last ? all.last() : all.nth(step.nth ?? 0)).click();
  } else if (step.do === 'pencil') {
    const skip = /^(back|leave|clear|commit|seal|undo)/;
    const keys = await page.$$eval(`${live} button[data-key]`, (bs) => bs.map((b) => [b.dataset.key, b.classList.contains('target')]));
    const key = (keys.find(([k, t]) => t && !skip.test(k)) ?? keys.find(([k]) => !skip.test(k)))?.[0];
    // the tap itself, not where the surface lays the control out: a ring's places may sit under its guide
    if (key !== undefined) await page.$eval(`${live} button[data-key="${key}"]`, (b) => b.click());
  } else if (step.do === 'sign') {
    await page.fill('.sign-form input', 'Ysolde');
    await page.click('.sign-form .sign');
    await page.waitForSelector('.opening-page');
  } else if (step.do === 'line') await page.locator('.opening-page button').last().click();
  else if (step.do === 'type') await page.fill('.sign-form input', 'Ysolde');
  await settle(page);
}

/** One case: whether its change showed, whether a reload drew the same, how many ledger names the browser kept after
 * the change, and the page's errors. `keeps`: what of the place the stub serves; `broken`: the browser's storage
 * refuses. */
export async function reloads(browser, screen, keeps, broken = false) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  try {
    if (broken) await page.addInitScript(() => Object.defineProperty(window, 'localStorage', { get() { throw new Error('storage refused'); } }));
    await stub(page, screen, keeps);
    await page.goto('http://gb.test/');
    if (screen.raw) await page.click('[data-plate="door"]');
    else await enter(page);
    await reach(page, screen.steps);
    await page.waitForTimeout(250);
    const found = await drawn(page);
    for (const step of screen.change) await change(page, step);
    await page.waitForTimeout(250);
    const before = await drawn(page);
    const drafts = broken ? 0 : await page.evaluate(DRAFTS);
    await page.goto('http://gb.test/');
    await enter(page);
    await page.waitForTimeout(400);
    const after = await drawn(page);
    if (process.env.SHOW === screen.name) console.log(`--${keeps} before\n${before}\n--after\n${after}`);
    return { changed: screen.change.length === 0 || found !== before, same: before === after, drafts, errors };
  } finally {
    await page.close();
  }
}

/** Runs every case six at a time, a line each into `lines`; whether all drew their change and the same after a
 * reload, with the ledger names a case names (`drafts`) kept. */
export async function runAll(browser, cases, lines) {
  let ok = true;
  for (let i = 0; i < cases.length; i += 6) {
    const batch = cases.slice(i, i + 6);
    const got = await Promise.all(batch.map((s) => reloads(browser, s, 'all').catch((e) => String(e.message).split('\n')[0])));
    batch.forEach((s, j) => {
      const r = got[j];
      const drafts = typeof r !== 'string' && s.drafts !== undefined && r.drafts !== s.drafts;
      const good = typeof r !== 'string' && r.changed && r.same && !drafts;
      if (!good) ok = false;
      lines.push(`${s.name}: ${typeof r === 'string' ? `error ${r}` : !r.changed ? 'the change drew nothing new'
        : drafts ? `${r.drafts} ledger names kept, wanted ${s.drafts}` : r.same ? 'same' : 'DIFFERENT'}`);
    });
  }
  return ok;
}

/** The first case that draws differently after a reload under `keeps`: a control's catch, or null when it missed. */
export async function firstCaught(browser, cases, keeps) {
  for (const screen of cases) {
    const r = await reloads(browser, screen, keeps).catch(() => null);
    if (r !== null && !r.same) return screen.name;
  }
  return null;
}
