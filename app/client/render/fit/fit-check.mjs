// What render/fit/fit.mjs asks of a drawn screen: the page itself never scrolls, every line of text and every control
// shows whole, and none of them spills out of the room's area it belongs to (`spills`). A box that scrolls on its own (a long list) is allowed, with its scrollbar shown, and then only the box
// itself has to show whole; a box the size of the screen that scrolls is the page scrolling, and is not. Runs inside the page: `cutOff` is passed to page.evaluate, so it closes over nothing.

/** The reasons the drawn page hides something from the player, empty when everything is in reach. With `column` set (the
 * phone's layout, whose counter is as tall as its stock and scrolls down: docs/decisions/presentation.md) a screen-sized box
 * may scroll down, and everything in it must still sit inside the screen's width. */
export function cutOff(column = false) {
  const SLACK = 1;
  const out = [];
  const page = document.scrollingElement;
  if (page.scrollHeight > innerHeight + SLACK) out.push(`the page scrolls ${page.scrollHeight - innerHeight}px down`);
  if (page.scrollWidth > innerWidth + SLACK) out.push(`the page scrolls ${page.scrollWidth - innerWidth}px across`);

  const name = (e) => `${e.tagName.toLowerCase()}${[...e.classList].slice(0, 2).map((c) => `.${c}`).join('')}`;
  const makesBlock = (s) => s.position !== 'static' || s.transform !== 'none' || s.filter !== 'none' || s.contain !== 'none';
  const scrolls = (v) => v === 'auto' || v === 'scroll';
  const shown = (e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true });

  /** The rect `e` is seen through: the viewport cut by every ancestor that clips it, up to the first box that scrolls
   * (whose own whole box must then show, so it is returned as `scroller` to be checked in its turn). */
  function window_(e) {
    let view = { left: -Infinity, top: -Infinity, right: Infinity, bottom: Infinity };
    let pos = getComputedStyle(e).position;
    for (let a = e.parentElement; a !== null && a !== document.documentElement; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (pos === 'fixed' && !(s.transform !== 'none' || s.filter !== 'none')) continue;
      if (pos === 'absolute' && !makesBlock(s)) continue;
      pos = s.position;
      const x = s.overflowX !== 'visible';
      const y = s.overflowY !== 'visible';
      if (!x && !y) continue;
      if ((x && scrolls(s.overflowX) && a.scrollWidth > a.clientWidth + SLACK) || (y && scrolls(s.overflowY) && a.scrollHeight > a.clientHeight + SLACK)) {
        return { view, scroller: a };
      }
      const r = a.getBoundingClientRect();
      const bl = parseFloat(s.borderLeftWidth); const bt = parseFloat(s.borderTopWidth);
      if (x) view = { ...view, left: Math.max(view.left, r.left + bl), right: Math.min(view.right, r.left + bl + a.clientWidth) };
      if (y) view = { ...view, top: Math.max(view.top, r.top + bt), bottom: Math.min(view.bottom, r.top + bt + a.clientHeight) };
    }
    const page_ = { left: Math.max(view.left, 0), top: Math.max(view.top, 0), right: Math.min(view.right, innerWidth), bottom: Math.min(view.bottom, innerHeight) };
    return { view: page_, scroller: null };
  }

  const cut = (r, v) => Math.max(v.left - r.left, r.right - v.right, v.top - r.top, r.bottom - v.bottom);
  const seen = new Set();
  const scrollers = new Set();
  function check(e, rects, what) {
    const found = window_(e);
    const { scroller } = found;
    const view = column ? { ...found.view, left: Math.max(found.view.left, 0), right: Math.min(found.view.right, innerWidth) } : found.view;
    if (scroller !== null) scrollers.add(scroller);
    const worst = Math.max(...[...rects].filter((r) => r.width > 1 && r.height > 1).map((r) => cut(r, view)));
    if (worst > SLACK) {
      const key = `${what} in ${name(e)}`;
      if (!seen.has(key)) { seen.add(key); out.push(`${key} cut off by ${Math.round(worst)}px`); }
    }
  }

  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const range = document.createRange();
  for (let t = walker.nextNode(); t !== null; t = walker.nextNode()) {
    const host = t.parentElement;
    if (t.textContent.trim() === '' || host === null || !shown(host)) continue;
    range.selectNodeContents(t);
    check(host, range.getClientRects(), `"${t.textContent.trim().slice(0, 24)}"`);
  }
  for (const c of document.querySelectorAll('button, input, select, textarea, a[href], [role="button"]')) {
    if (shown(c)) check(c, [c.getBoundingClientRect()], 'a control');
  }
  for (let pending = [...scrollers]; pending.length > 0;) {
    const box = pending.pop();
    const r = box.getBoundingClientRect();
    if (r.width >= innerWidth - SLACK && r.height >= innerHeight - SLACK) {
      if (column && box.scrollWidth <= box.clientWidth + SLACK) continue;
      out.push(`the screen (${name(box)}) scrolls ${box.scrollHeight - box.clientHeight}px down`);
      continue;
    }
    if (getComputedStyle(box).scrollbarWidth === 'none') out.push(`${name(box)} scrolls with its scrollbar hidden`);
    const before = scrollers.size;
    check(box, [box.getBoundingClientRect()], 'a scrolling box');
    if (scrollers.size > before) pending = [...scrollers].slice(before).concat(pending);
  }
  return out;
}

/** The words and controls that stick out past the edge of the ring sheet that holds them. A sheet does not clip, so what runs
 * over its edge still lies inside the screen and is read as whole by `cutOff`, yet sits on the dark room instead of the card (down the sheet's own scroll is not past it: `cutOff` reads what that hides).
 * Runs inside the page, like `cutOff`. */
export function pastSheet(sel) {
  const SLACK = 1;
  const out = [];
  const name = (e) => `${e.tagName.toLowerCase()}${[...e.classList].slice(0, 2).map((c) => `.${c}`).join('')}`;
  const shown = (e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const range = document.createRange();
  for (const sheet of document.querySelectorAll(sel)) {
    if (!shown(sheet)) continue;
    const s = sheet.getBoundingClientRect();
    const scrollsDown = getComputedStyle(sheet).overflowY === 'auto' && sheet.scrollHeight > sheet.clientHeight + SLACK;
    const past = (r) => Math.max(s.left - r.left, r.right - s.right, scrollsDown ? 0 : Math.max(s.top - r.top, r.bottom - s.bottom));
    const seen = new Set();
    const note = (e, what, by) => {
      const key = `${what} in ${name(e)}`;
      if (by > SLACK && !seen.has(key)) { seen.add(key); out.push(`${key} runs ${Math.round(by)}px past its sheet`); }
    };
    const walker = document.createTreeWalker(sheet, NodeFilter.SHOW_TEXT);
    for (let t = walker.nextNode(); t !== null; t = walker.nextNode()) {
      const host = t.parentElement;
      if (t.textContent.trim() === '' || host === null || !shown(host)) continue;
      range.selectNodeContents(t);
      for (const r of range.getClientRects()) if (r.width > 1 && r.height > 1) note(host, `"${t.textContent.trim().slice(0, 24)}"`, past(r));
    }
    for (const c of sheet.querySelectorAll('button, input, select, textarea, a[href], [role="button"]')) if (shown(c)) note(c, 'a control', past(c.getBoundingClientRect()));
    for (const c of sheet.querySelectorAll('.cord-art')) if (shown(c)) note(c, 'the drawing', past(c.getBoundingClientRect()));
  }
  return out;
}

/** The words of a control inside `sel` that run out of the control's own box. A control's text may still lie whole inside the
 * screen (`cutOff` reads that as fine) while it overflows its button onto the button beside it. Runs inside the page, like `cutOff`. */
export function pastOwnBox(sel) {
  const SLACK = 1;
  const out = [];
  const name = (e) => `${e.tagName.toLowerCase()}${[...e.classList].slice(0, 2).map((c) => `.${c}`).join('')}`;
  const shown = (e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const range = document.createRange();
  const seen = new Set();
  for (const c of document.querySelectorAll(`${sel} :is(button, [role="button"], a[href], label)`)) {
    if (!shown(c)) continue;
    const b = c.getBoundingClientRect();
    const walker = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
    for (let t = walker.nextNode(); t !== null; t = walker.nextNode()) {
      if (t.textContent.trim() === '' || !shown(t.parentElement)) continue;
      range.selectNodeContents(t);
      const by = Math.max(0, ...[...range.getClientRects()].filter((r) => r.width > 1 && r.height > 1)
        .map((r) => Math.max(b.left - r.left, r.right - b.right, b.top - r.top, r.bottom - b.bottom)));
      const key = `"${t.textContent.trim().slice(0, 24)}" in ${name(c)}`;
      if (by > SLACK && !seen.has(key)) { seen.add(key); out.push(`${key} runs ${Math.round(by)}px out of its control`); }
    }
  }
  return out;
}

/** The words inside `sel` that only fit their box by breaking in the middle without a hyphen. With the break-anywhere
 * fallback (`overflow-wrap`) off, a word the box is too narrow for either hyphenates or runs out of its box, and a box a word
 * runs out of is read as such: the screen's own CSS would hide that with an unmarked break. Runs inside the page, like `cutOff`. */
export function splitWords(sel) {
  const SLACK = 1;
  const out = [];
  const name = (e) => `${e.tagName.toLowerCase()}${[...e.classList].slice(0, 2).map((c) => `.${c}`).join('')}`;
  const shown = (e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const style = document.createElement('style');
  style.textContent = `${sel}, ${sel} * { overflow-wrap: normal !important; word-break: normal !important; }`;
  document.head.append(style);
  const range = document.createRange();
  const seen = new Set();
  for (const root of document.querySelectorAll(sel)) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let t = walker.nextNode(); t !== null; t = walker.nextNode()) {
      const host = t.parentElement;
      if (t.textContent.trim() === '' || !shown(host)) continue;
      let box = host;
      while (getComputedStyle(box).display.startsWith('inline') && box.parentElement !== root) box = box.parentElement;
      const b = box.getBoundingClientRect();
      range.selectNodeContents(t);
      const by = Math.max(0, ...[...range.getClientRects()].filter((r) => r.width > 1 && r.height > 1).map((r) => Math.max(b.left - r.left, r.right - b.right)));
      const key = `"${t.textContent.trim().slice(0, 24)}" in ${name(box)}`;
      if (by > SLACK && !seen.has(key)) { seen.add(key); out.push(`${key} breaks inside a word or runs ${Math.round(by)}px out of its box`); }
    }
  }
  style.remove();
  return out;
}

/** The boxes on the drawn page that scroll their own contents, as `tag.class` names: for a screen that has room to show
 * everything at once, where even an inner scroll means something was hidden. Runs inside the page, like `cutOff`. */
export function innerScrolls() {
  const scrolls = (v) => v === 'auto' || v === 'scroll';
  return [...document.querySelectorAll('body *')].filter((e) => {
    const s = getComputedStyle(e);
    return e.checkVisibility() && ((scrolls(s.overflowY) && e.scrollHeight > e.clientHeight + 1) || (scrolls(s.overflowX) && e.scrollWidth > e.clientWidth + 1));
  }).map((e) => `${e.tagName.toLowerCase()}${[...e.classList].slice(0, 2).map((c) => `.${c}`).join('')} by ${Math.max(e.scrollHeight - e.clientHeight, e.scrollWidth - e.clientWidth)}px`);
}

/** The text and controls the box at `sel` lies over, so a card laid on the room hides nothing (the end card): each
 * visible element with words of its own, or a button, whose box meets the card's and is neither inside it nor holding
 * it. Runs inside the page: passed to page.evaluate with `sel`. */
export function coveredBy(sel) {
  const card = document.querySelector(sel);
  if (card === null) return [`${sel} is not drawn`];
  const r = card.getBoundingClientRect();
  const out = [];
  for (const e of document.querySelectorAll('body *')) {
    if (card.contains(e) || e.contains(card) || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const words = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim() !== '') || e.tagName === 'BUTTON';
    const b = e.getBoundingClientRect();
    if (!words || b.width === 0 || b.height === 0) continue;
    if (b.left < r.right && b.right > r.left && b.top < r.bottom && b.bottom > r.top) {
      out.push(`${sel} lies over ${e.tagName.toLowerCase()}${[...e.classList].slice(0, 2).map((c) => `.${c}`).join('')}`);
    }
  }
  return out;
}

/** The reasons something the player reads or presses spills out of the room's area it belongs to (the wall, the counter
 * top, the ledger, the bar: each child of the drawn `.counter`) into a neighbour, where it is not clipped but sits over
 * the neighbour's things. Runs inside the page, like `cutOff`. */
export function spills() {
  const SLACK = 1;
  const out = [];
  const name = (e) => `${e.tagName.toLowerCase()}${[...e.classList].slice(0, 2).map((c) => `.${c}`).join('')}`;
  const PAPER = 'button, [role="button"], .slip, .note, .case-slot, .trade-card, .held, .portrait, .plaque, .keep';
  /** What shows of `e`: the box of the outermost ancestor inside `area` that clips or scrolls it (`cutOff` reads what is
   * hidden inside such a box), else `rect`. */
  const seenAs = (e, rect, area) => {
    let shown = rect;
    for (let a = e.parentElement; a !== null && a !== area; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible') shown = a.getBoundingClientRect();
    }
    return shown;
  };
  for (const room of document.querySelectorAll('.counter')) {
    if (!room.checkVisibility()) continue;
    for (const area of room.children) {
      if (area.classList.contains('scene-pane') || !area.checkVisibility()) continue;
      const a = area.getBoundingClientRect();
      const past = (r) => Math.max(a.left - r.left, r.right - a.right, a.top - r.top, r.bottom - a.bottom);
      const boxes = [...area.querySelectorAll(PAPER)].filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
        .map((e) => [e, seenAs(e, e.getBoundingClientRect(), area)]);
      const walker = document.createTreeWalker(area, NodeFilter.SHOW_TEXT);
      const range = document.createRange();
      for (let t = walker.nextNode(); t !== null; t = walker.nextNode()) {
        if (t.textContent.trim() === '' || t.parentElement === null || !t.parentElement.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
        range.selectNodeContents(t);
        for (const r of range.getClientRects()) boxes.push([t.parentElement, seenAs(t.parentElement, r, area)]);
      }
      const seen = new Set();
      for (const [e, r] of boxes) {
        if (r.width <= 1 || r.height <= 1) continue;
        const by = past(r);
        const key = `${name(e)} out of ${name(area)}`;
        if (by > SLACK && !seen.has(key)) { seen.add(key); out.push(`${key} by ${Math.round(by)}px`); }
      }
    }
  }
  return out;
}
