// The other half of the tag: a code typed (or arriving by link), what it would move once looked up, and Join, which
// commits only on yes. Over the cap Join is dead: it shakes and says nothing, the line above it already did.
import { el, inert } from '../counter/dom';
import type { Look } from './model';
import { pb } from './sheet';
import { DEVICE } from './text';

export interface JoinHands {
  /** Each keystroke, so a redraw keeps what is typed. */
  typed(code: string): void;
  check(code: string): void;
  join(): void;
  cancel(): void;
}

export interface JoinFace {
  typed: string;
  /** The code `look` answers for: the one Join sends. */
  code: string;
  look: Look | null;
  line: string | null;
}

function field(doc: Document, typed: string, hands: JoinHands): HTMLElement {
  const input = el(doc, 'input', 'field codein');
  input.value = typed;
  input.placeholder = 'ABCD-EFGH';
  input.autocomplete = 'off';
  input.autocapitalize = 'characters';
  input.spellcheck = false;
  input.maxLength = 24;
  input.setAttribute('aria-label', DEVICE.enterLabel);
  input.addEventListener('input', () => hands.typed(input.value));
  const check = el(doc, 'button', 'pb strong', DEVICE.check);
  check.type = 'submit';
  const form = el(doc, 'form', 'lane-row', input, check);
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const code = input.value.trim();
    if (code !== '') hands.check(code);
  });
  return form;
}

function said(doc: Document, line: string): HTMLElement {
  const p = el(doc, 'p', 'slipline look', line);
  p.setAttribute('role', 'status');
  p.tabIndex = -1;
  return p;
}

function answer(doc: Document, look: Look, hands: JoinHands): HTMLElement[] {
  if (look.kind === 'same' || look.kind === 'refused') return [said(doc, look.line)];
  const yes = look.kind === 'over' ? inert(doc, 'pb strong join', DEVICE.join) : pb(doc, DEVICE.join, () => hands.join(), true, 'join');
  return [said(doc, look.line), el(doc, 'div', 'foot', pb(doc, DEVICE.cancel, () => hands.cancel(), false, 'cancel'), yes)];
}

/** `titled` gives the part its own heading, when the sheet also shows this shop's code above it. */
export function enterPart(doc: Document, face: JoinFace, titled: boolean, hands: JoinHands): HTMLElement {
  const part = el(doc, 'section', 'enter');
  part.setAttribute('aria-label', DEVICE.enterHeading);
  if (titled) part.append(el(doc, 'h3', '', DEVICE.enterHeading));
  part.append(field(doc, face.typed, hands));
  if (face.look !== null) part.append(...answer(doc, face.look, hands));
  if (face.line !== null) part.append(said(doc, face.line));
  return part;
}
