// The action vocabulary's rule over one drawn screen (docs/decisions/principles.md, "One action, one word, one place"),
// by `data-action` id and `data-region`, never by matching words: every control is an action or a marked surface
// control; each action sits in its own region with its vocabulary label; within one decision no two different actions
// share an outcome; no action is visible twice on one screen; at most one control advances the talk, and at most one
// live control ends the slot; a control greyed until it is introduced keeps its name with "not yet introduced" added
// and stays a button (a control a screen says is held, `held`, keeps its name with that line instead), and Menu is never greyed. `collect` runs in the page; `violations` runs in node.

/** What the page drew on its top layer (a sheet or working over the room, else the room): every visible button, with
 * its action or surface-control mark, region, decision and text. */
export function collect() {
  const decisions = [...document.querySelectorAll('[data-decision]')];
  const shown = (e) => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const top = [...document.querySelectorAll('#game > .layer')].at(-1);
  return [...(top?.querySelectorAll('button') ?? [])].filter(shown).map((b) => ({
    action: b.dataset.action ?? null,
    fill: b.dataset.fill === undefined ? {} : JSON.parse(b.dataset.fill),
    control: b.dataset.control ?? null,
    region: b.closest('[data-region]')?.dataset.region ?? null,
    decision: decisions.indexOf(b.closest('[data-decision]')),
    text: b.textContent.trim().replace(/[ \t\r\n]+/g, ' '), // a non-breaking space stays one
    greyed: b.dataset.greyed !== undefined,
    name: b.getAttribute('aria-label'),
    live: b.getAttribute('aria-disabled') !== 'true' && !b.disabled,
    stoodDown: b.dataset.stoodDown !== undefined,
  }));
}

/** The fill fields that say which thing an action acts on: two controls with the same action on the same thing are one. */
const IDENTITY = ['visit', 'name', 'recipe', 'sourcing', 'threading', 'ring'];

/** Which action on which thing a control is: its id, or the id it is the same as, with the thing it acts on. */
function whichOf(c, def) {
  const thing = IDENTITY.filter((k) => c.fill[k] !== undefined).map((k) => `${k}=${c.fill[k]}`).join(',');
  return `${def.same ?? c.action}${thing === '' ? '' : ` (${thing})`}`;
}

/** The reasons `drawn` breaks the rule, empty when it keeps it. `actions` is the vocabulary's table. */
export function violations(drawn, actions, labelOf, held = {}) {
  const out = [];
  if (drawn.length === 0) out.push('no controls drawn: the screen never came up');
  for (const c of drawn) {
    if (c.action === null) {
      if (c.control === null) out.push(`a button outside the vocabulary: "${c.text}"`);
      continue;
    }
    const def = actions[c.action];
    if (def === undefined) { out.push(`${c.action}: not in the vocabulary`); continue; }
    if (c.region !== def.region) out.push(`${c.action}: drawn in ${c.region}, belongs in ${def.region}`);
    const label = labelOf(c.action, c.fill);
    const plain = (t) => t.replaceAll('\u00a0', ' ');
    if (!plain(c.text).startsWith(plain(label))) out.push(`${c.action}: says "${c.text}", the vocabulary says "${label}"`);
    if (/\d [A-Za-z]/.test(plain(String(c.fill.lands ?? ''))) && !/\d\u00a0[A-Za-z]/.test(c.text)) out.push(`${c.action}: "${c.text}" splits the landing's day number from its month`);
  }
  const ids = drawn.filter((c) => c.action !== null && actions[c.action] !== undefined);
  for (const c of ids.filter((x) => x.greyed)) {
    if (c.action === 'menu') out.push('menu: greyed, and Menu is never greyed');
    const why = held[c.action] ?? 'not yet introduced';
    if (c.name !== `${labelOf(c.action, c.fill)}, ${why}`) out.push(`${c.action}: greyed, its name says "${c.name}"`);
  }
  for (const c of ids.filter((x) => x.stoodDown && x.live)) out.push(`${c.action}: stood down but live`);
  const passing = ids.filter((c) => c.live && actions[c.action].passes === true);
  if (passing.length > 1) out.push(`${passing.map((c) => c.action).join(' and ')} both end the slot`);
  const advances = ids.filter((c) => actions[c.action].outcome === 'next_line');
  if (advances.length > 1) out.push(`${advances.length} controls advance the talk`);
  const which = ids.map((c) => whichOf(c, actions[c.action]));
  for (const w of new Set(which.filter((w, i) => which.indexOf(w) !== i))) out.push(`${w} is visible twice on one screen`);
  for (const d of new Set(ids.map((c) => c.decision).filter((d) => d >= 0))) {
    const seen = new Map();
    for (const id of new Set(ids.filter((c) => c.decision === d).map((c) => c.action))) {
      const { outcome } = actions[id];
      if (seen.has(outcome)) out.push(`${seen.get(outcome)} and ${id} both: ${outcome}`);
      else seen.set(outcome, id);
    }
    for (const c of ids.filter((x) => x.decision === d)) {
      const repeats = ids.filter((x) => x.decision === d && x.action === c.action).length;
      if (repeats > 1 && actions[c.action].content !== true && c === ids.find((x) => x.decision === d && x.action === c.action)) {
        out.push(`${c.action} drawn ${repeats} times in one decision`);
      }
    }
  }
  return out;
}

/** Where a price's card sits against the choices it is read from (runs in the page): under the choices (on the wall, and
 * at the counter on a phone), the pixels from the lowest of them to the card's top; on the counter top (at the counter on
 * a wide screen), the pixels from the card's right edge to the ledger's. A string names a card whose rows do not follow
 * the choices' order and words, or that covers the stock, a tool or the candle; null when the screen draws no card. */
export function termsGap() {
  const card = [...document.querySelectorAll('.terms-card')].find((c) => c.checkVisibility());
  if (card === undefined) return null;
  const asks = [...document.querySelectorAll('[data-action="ask_term"], [data-action="note_term"]')].filter((b) => b.checkVisibility());
  if (asks.length === 0) return 'no price choices beside the card';
  const heads = [...card.querySelectorAll('.term > .k')].map((k) => k.textContent.trim());
  if (heads.join('|') !== asks.map((b) => b.textContent.trim()).join('|')) return `the card's rows read ${heads.join(', ')}, not its choices in order`;
  const r = card.getBoundingClientRect();
  if (!card.parentElement.classList.contains('surface')) return Math.round(r.top - Math.max(...asks.map((b) => b.getBoundingClientRect().bottom)));
  const meets = (e) => { const b = e.getBoundingClientRect(); return b.width > 0 && r.left < b.right && b.left < r.right && r.top < b.bottom && b.top < r.bottom; };
  const covered = [...card.parentElement.querySelectorAll(':scope > .stock, :scope > .trays, :scope > .obj, :scope > .candle-slot')].filter(meets);
  if (covered.length > 0) return `the card covers ${covered.map((e) => e.className.split(' ')[0]).join(', ')}`;
  return Math.round(document.querySelector('.counter > .ledger-col').getBoundingClientRect().left - r.right);
}

/** The card sits directly under its choices, a few pixels below the last, or on the counter top a few pixels from the
 * ledger's edge: never above, never a screen away. */
export const NEAR = 24;
export function placed(gap) {
  if (gap === null) return 'no terms card drawn';
  if (typeof gap === 'string') return gap;
  return gap >= 0 && gap <= NEAR ? null : `the terms card's top is ${gap}px from its last choice, not 0 to ${NEAR}`;
}

/** The fade at the room's foot on a phone, read from computed style (runs in the page): whether the layer overflows, the
 * fade's opacity at the top of the scroll, and again once scrolled to the end. */
export async function cueStates() {
  const layer = document.querySelector('.counter-layer');
  const opacity = () => getComputedStyle(layer, '::after').opacity;
  const over = layer.scrollHeight > layer.clientHeight + 1;
  const top = opacity();
  layer.scrollTop = layer.scrollHeight;
  await new Promise((done) => setTimeout(done, 100));
  return { over, top, end: opacity() };
}

/** The fade shows while more is below and is gone at the end; a room that fits has none. A price on a phone must
 * overflow, or the check would pass on nothing. */
export function cued({ over, top, end }, required) {
  if (!over) return required ? 'the room does not overflow: the foot fade is unchecked' : top === '0' ? null : `the room fits but the foot fade shows (${top})`;
  if (top !== '1') return `more is below but the foot fade is ${top}, not 1`;
  return end === '0' ? null : `scrolled to the end the foot fade is still ${end}`;
}
