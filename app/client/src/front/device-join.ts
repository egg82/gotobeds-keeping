// The other half of the door: a code typed (or arriving by link), what it would move once looked up, and Join, which
// commits only on yes. Over the cap Join is dead: it shakes and says nothing, the line above it already did.
import { el, inert } from '../counter/dom';
import type { Look } from './model';
import { button } from './stage';
import { DEVICE } from './text';

export interface JoinHands {
  check(code: string): void;
  join(): void;
  cancel(): void;
}

export interface JoinFace {
  typed: string;
  look: Look | null;
  line: string | null;
}

function field(doc: Document, typed: string, hands: JoinHands): HTMLElement {
  const input = el(doc, 'input', 'code-field');
  input.value = typed;
  input.placeholder = 'ABCD-EFGH';
  input.autocomplete = 'off';
  input.autocapitalize = 'characters';
  input.spellcheck = false;
  input.maxLength = 24;
  input.setAttribute('aria-label', DEVICE.enterLabel);
  const form = el(doc, 'form', 'field-row', input, button(doc, 'check', () => {}, DEVICE.check));
  form.querySelector('button')!.type = 'submit';
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const code = input.value.trim();
    if (code !== '') hands.check(code);
  });
  return form;
}

function answer(doc: Document, look: Look, hands: JoinHands): HTMLElement[] {
  const said = el(doc, 'p', 'front-note', look.line);
  if (look.kind === 'same' || look.kind === 'refused') return [said];
  const yes = look.kind === 'over' ? inert(doc, 'obj join', DEVICE.join) : button(doc, 'join', () => hands.join(), DEVICE.join);
  return [said, el(doc, 'div', 'choice', yes, button(doc, 'cancel', () => hands.cancel(), DEVICE.cancel))];
}

export function enterPart(doc: Document, face: JoinFace, hands: JoinHands): HTMLElement {
  const part = el(doc, 'section', 'enter', el(doc, 'h2', 'section-title', DEVICE.enterHeading), field(doc, face.typed, hands));
  if (face.look !== null) part.append(...answer(doc, face.look, hands));
  if (face.line !== null) part.append(el(doc, 'p', 'front-note', face.line));
  return part;
}
