// The action vocabulary's gate in a real browser (docs/decisions/principles.md, "One action, one word, one place"):
// every screen in render/screens.mjs, at phone and desktop width, holds to src/actions/vocabulary.ts by `data-action`
// and region. The page is the built bundle with its API stubbed from captured fixtures and no art, so it needs neither
// a server nor the bought art. A screen marked `xfail` must fail with exactly its expected reason (strict: passing
// fails the run). Every screen's endless motion is held too (rest.mjs). Planted breakages prove the gate can fail.
// Usage: npm run build && node render/actions.mjs
// To look at the screens: SHOTS=<dir> saves a picture of each, ASSETS=<assets volume> draws them with the art.
import { build } from 'esbuild';
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { collect, cued, cueStates, placed, termsGap, violations } from './actions-check.mjs';
import { endless, HELD } from './rest.mjs';
import { SCREENS } from './screens.mjs';
import { reach, stub } from './stage.mjs';

const SIZES = [[390, 844], [1440, 900]];
const bundled = await build({ entryPoints: ['src/actions/vocabulary.ts'], bundle: true, platform: 'node', format: 'esm', write: false, logLevel: 'warning' });
const ran = new Set();
const { ACTIONS, labelOf } = await import(`data:text/javascript;base64,${Buffer.from(bundled.outputFiles[0].text).toString('base64')}`);

async function drawn(browser, screen, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, screen);
  await reach(page, screen);
  if (plant !== undefined) await page.evaluate(plant);
  if (process.env.SHOTS !== undefined && plant === undefined) {
    mkdirSync(process.env.SHOTS, { recursive: true });
    await page.screenshot({ path: `${process.env.SHOTS}/${screen.name.replace(/[^a-z0-9]+/gi, '-')}-${width}.png` });
  }
  const got = await page.evaluate(collect);
  const names = [...new Set(await page.evaluate(endless))];
  names.forEach((name) => ran.add(name));
  const restless = names.filter((name) => !HELD.includes(name)).map((name) => `${name} never comes to rest`);
  const gap = screen.terms === true ? placed(await page.evaluate(termsGap)) : null;
  const cue = screen.terms === true && width < 600 ? cued(await page.evaluate(cueStates), screen.cue === true) : null;
  await page.close();
  return [...violations(got, ACTIONS, labelOf, screen.held), ...restless, ...(gap === null ? [] : [gap]), ...(cue === null ? [] : [cue])];
}

/** Breakages put into a drawn screen, each of which the gate must report: [screen, change, true when only a phone has it]. */
const PLANTS = {
  'Go on moved into the choices row': ['first visit, mid-lines', () => document.querySelector('.choices').append(document.querySelector('[data-action="go_on"]'))],
  'a choice relabelled': ['diagnosis decision', () => { document.querySelector('[data-action="turn_down"]').textContent = 'Send them off'; }],
  'two choices with one outcome': ['diagnosis decision', () => {
    const extra = document.querySelector('[data-action="turn_down"]').cloneNode();
    Object.assign(extra.dataset, { action: 'let_go', fill: '{"who":"them"}' });
    extra.textContent = 'Let them go';
    document.querySelector('.choices').append(extra);
  }],
  'a button written outside the vocabulary': ['diagnosis decision', () => document.querySelector('.choices').append(Object.assign(document.createElement('button'), { textContent: 'Maybe later' }))],
  'a hand-over button back on the wall': ['the tea made for Bryony: her note says when she calls back', () => {
    const note = document.querySelector('[data-region="wall"] .note');
    const hand = Object.assign(document.createElement('button'), { textContent: 'Hand over' });
    Object.assign(hand.dataset, { action: 'note_hand_over', fill: JSON.stringify({ visit: note.dataset.visit }) });
    note.append(hand);
  }],
  'a note\'s set-aside drawn twice': ['owed remedy on the shelf, nothing set aside', () => {
    const aside = document.querySelector('[data-action="set_aside"]');
    aside.after(aside.cloneNode(true));
  }],
  'the closing line\'s Go on ending the slot': ['resting, the slot done', () => {
    document.querySelector('.slip [data-action="go_on"]').dataset.action = 'end_slot_go';
  }],
  'a greyed control without its name': ['introduce: the bar greyed at the opening', () => {
    document.querySelector('[data-greyed]').removeAttribute('aria-label');
  }],
  'Menu greyed': ['introduce: the bar greyed at the opening', () => { document.querySelector('[data-action="menu"]').dataset.greyed = 'menu'; }],
  'the terms card above its choices, or on the counter top over the stock': ['terms decision', () => {
    const card = [...document.querySelectorAll('.terms-card')].find((c) => c.checkVisibility());
    if (card.parentElement.classList.contains('surface')) card.style.justifySelf = 'start';
    else card.parentElement.prepend(card);
  }],
  'the terms card\'s rows out of its choices\' order': ['terms decision', () => {
    const card = [...document.querySelectorAll('.terms-card')].find((c) => c.checkVisibility());
    card.prepend(card.querySelector('.term:last-of-type'));
  }],
  'the terms card a screen below its choices on the wall': ['terms asked from the wall', () => { document.querySelector('.terms-card').style.marginTop = '300px'; }],
  'the foot fade left on at the end of the scroll': ['terms asked from the wall', () => { document.head.append(Object.assign(document.createElement('style'), { textContent: '.counter-layer::after { opacity: 1 !important; }' })); }, true],
  'the foot fade never shown': ['terms asked from the wall', () => { document.head.append(Object.assign(document.createElement('style'), { textContent: '.counter-layer::after { opacity: 0 !important; }' })); }, true],
  'End naming the wrong landing': ['resting, the slot done', () => {
    const end = document.querySelector('[data-action="end_slot"]');
    end.lastElementChild.textContent = 'End night \u00b7 to night';
  }],
  'End breaking its date at a plain space': ['ask decision', () => {
    const end = document.querySelector('[data-action="end_slot"]');
    end.lastElementChild.textContent = end.textContent.replaceAll('\u00a0', ' ');
  }],
  'a listed ring\'s Renew back on the wall': ['back room, a ring due this week on the night list', () => {
    const renew = document.querySelector('[data-action="renew_slip"]').cloneNode(true);
    renew.dataset.action = 'renew';
    document.querySelector('.renew-bar').append(renew);
  }],
  'an endless animation left running': ['resting, with a commission on the wall', () => {
    document.querySelector('.portrait, .plaque').animate({ opacity: [1, 0.5] }, { duration: 900, iterations: Infinity, id: 'planted' });
  }],
  'a bar control drawn twice': ['resting, with a commission on the wall', () => {
    const calendar = document.querySelector('[data-action="open_calendar"]');
    calendar.after(calendar.cloneNode(true));
  }],
};

/** One screen's line and whether it keeps the rule (an xfail screen keeps it by failing exactly as expected). */
function verdict(screen, size, found) {
  const where = `${size[0]} wide, ${screen.name}`;
  if (screen.xfail === undefined) return [found.length === 0, `${where}: ${found.length === 0 ? 'ok' : found.join('; ')}`];
  const as = found.length === 1 && found[0] === screen.expect;
  const why = as ? `xfail (${screen.xfail})` : found.length === 0 ? `XPASS (strict): ${screen.xfail} keeps the rule now, so remove the mark`
    : `fails otherwise: ${found.join('; ')}`;
  return [as, `${where}: ${why}`];
}

const jobs = SIZES.flatMap((size) => [
  ...SCREENS.map((screen) => async (browser) => verdict(screen, size, await drawn(browser, screen, size))),
  ...Object.entries(PLANTS).filter(([, [, , phone]]) => phone !== true || size[0] < 600).map(([name, [on, plant]]) => async (browser) => {
    const caught = await drawn(browser, SCREENS.find((s) => s.name === on), size, plant);
    return [caught.length > 0, `${size[0]} wide, plant "${name}": ${caught.length > 0 ? 'caught' : 'MISSED'}`];
  }),
]);

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const results = new Array(jobs.length);
let next = 0;
const worker = async () => {
  while (next < jobs.length) {
    const i = next++;
    results[i] = await jobs[i](browser).catch((e) => [false, `job ${i}: ${String(e.message).split('\n')[0]}`]);
  }
};
await Promise.all(Array.from({ length: 6 }, worker));
await browser.close();
for (const name of HELD.filter((held) => !ran.has(held))) results.push([false, `${name}: held as never coming to rest, but no screen runs it, so take it off HELD`]);
for (const [, line] of results) console.log(line);
process.exit(results.every(([ok]) => ok) ? 0 : 1);
