// The action vocabulary's rule over one drawn screen (docs/decisions/principles.md, "One action, one word, one place"),
// by `data-action` id and `data-region`, never by matching words: every control is an action or a marked surface
// control; each action sits in its own region with its vocabulary label; within one decision no two different actions
// share an outcome; no action is visible twice on one screen; at most one control advances the talk, and at most one
// live control ends the slot; a control greyed until it is introduced keeps its name with "not yet introduced" added
// and stays a button, and Menu is never greyed. `collect` runs in the page; `violations` runs in node.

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
    text: b.textContent.trim().replace(/\s+/g, ' '),
    greyed: b.dataset.greyed !== undefined,
    name: b.getAttribute('aria-label'),
    live: b.getAttribute('aria-disabled') !== 'true' && !b.disabled,
    stoodDown: b.dataset.stoodDown !== undefined,
  }));
}

/** The fill fields that say which thing an action acts on: two controls with the same action on the same thing are one. */
const IDENTITY = ['visit', 'name', 'recipe', 'sourcing', 'threading'];

/** Which action on which thing a control is: its id, or the id it is the same as, with the thing it acts on. */
function whichOf(c, def) {
  const thing = IDENTITY.filter((k) => c.fill[k] !== undefined).map((k) => `${k}=${c.fill[k]}`).join(',');
  return `${def.same ?? c.action}${thing === '' ? '' : ` (${thing})`}`;
}

/** The reasons `drawn` breaks the rule, empty when it keeps it. `actions` is the vocabulary's table. */
export function violations(drawn, actions, labelOf) {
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
    if (!c.text.startsWith(label)) out.push(`${c.action}: says "${c.text}", the vocabulary says "${label}"`);
  }
  const ids = drawn.filter((c) => c.action !== null && actions[c.action] !== undefined);
  for (const c of ids.filter((x) => x.greyed)) {
    if (c.action === 'menu') out.push('menu: greyed, and Menu is never greyed');
    if (c.name !== `${labelOf(c.action, c.fill)}, not yet introduced`) out.push(`${c.action}: greyed, its name says "${c.name}"`);
  }
  for (const c of ids.filter((x) => x.stoodDown)) {
    if (c.name !== `${labelOf(c.action, c.fill)}: use Go on`) out.push(`${c.action}: stood down, its name says "${c.name}"`);
    if (c.live) out.push(`${c.action}: stood down but live`);
    if (!ids.some((x) => x.action === 'go_on_slot' && x.live)) out.push(`${c.action}: stood down with no Go on to point at`);
  }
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
