// This shop's transfer code on its tag: the code as two groups for reading aloud, a link that carries it, and when it
// stops working as a clock time. A new code is made only when asked.
import { el } from '../counter/dom';
import { groups, joinLink, spelled, until } from './link';
import { piece } from './scene';
import { button } from './stage';
import { DEVICE, goodUntil } from './text';

export interface CodeFace {
  code: string;
  endsAt: number;
}

export interface CodeHands {
  again(): void;
}

function linkRow(doc: Document, link: string): HTMLElement {
  const field = el(doc, 'input', 'link-field');
  field.value = link;
  field.readOnly = true;
  field.setAttribute('aria-label', DEVICE.linkLabel);
  field.addEventListener('focus', () => field.select());
  const copy = button(doc, 'copy', () => {
    void navigator.clipboard.writeText(link).then(() => {
      copy.textContent = DEVICE.copied;
      window.setTimeout(() => { copy.textContent = DEVICE.copy; }, 1800);
    }).catch(() => field.select());
  }, DEVICE.copy);
  return el(doc, 'div', 'link-row', field, copy);
}

/** The live code, or its place held by `line` (the code ran out, or none could be made) and the way to ask again. */
export function codeTag(doc: Document, face: CodeFace | null, line: string | null, origin: string, hands: CodeHands): HTMLElement {
  const tag = el(doc, 'section', 'slip tag');
  tag.setAttribute('aria-label', DEVICE.codeHeading);
  tag.append(piece(doc, 'props', 'cord_knots', 'var(--su)', 'cord grade'), el(doc, 'h2', 'section-title', DEVICE.codeHeading));
  if (face !== null) {
    const code = el(doc, 'p', 'code', ...groups(face.code).map((g) => el(doc, 'span', 'group', g)));
    code.setAttribute('aria-label', spelled(face.code));
    tag.append(code, el(doc, 'p', 'until', goodUntil(until(face.endsAt))), linkRow(doc, joinLink(origin, face.code)));
  }
  if (line !== null) tag.append(el(doc, 'p', 'until', line));
  tag.append(button(doc, 'again', () => hands.again(), DEVICE.newCode));
  return tag;
}
