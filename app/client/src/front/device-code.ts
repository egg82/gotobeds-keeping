// This shop's transfer code on its tag: the code as two groups for reading aloud, a link that carries it, and when it
// stops working as a clock time. A new code is made only when asked.
import { sprite } from '../counter/art';
import { el } from '../counter/dom';
import { groups, joinLink, spelled, until } from './link';
import { pb } from './sheet';
import { DEVICE, goodUntil } from './text';

export interface CodeFace {
  code: string;
  endsAt: number;
}

export interface CodeHands {
  again(): void;
}

function linkRow(doc: Document, link: string): HTMLElement {
  const field = el(doc, 'input', 'field');
  field.value = link;
  field.readOnly = true;
  field.setAttribute('aria-label', DEVICE.linkLabel);
  field.addEventListener('focus', () => field.select());
  const copy = pb(doc, DEVICE.copy, () => {
    void navigator.clipboard.writeText(link).then(() => {
      copy.textContent = DEVICE.copied;
      window.setTimeout(() => { copy.textContent = DEVICE.copy; }, 1800);
    }).catch(() => field.select());
  }, true, 'copy');
  return el(doc, 'div', 'lane-row', field, copy);
}

/** The live code, or its place held by `line` (the code ran out, or none could be made) and the way to ask again. */
export function codeTag(doc: Document, face: CodeFace | null, line: string | null, origin: string, hands: CodeHands): HTMLElement {
  const tag = el(doc, 'div', 'tag');
  tag.setAttribute('role', 'group');
  tag.setAttribute('aria-label', DEVICE.codeHeading);
  const cord = sprite(doc, 'props', 'cord_knots', 'cord fogged', '2');
  cord.setAttribute('aria-hidden', 'true');
  tag.append(cord, el(doc, 'h3', '', DEVICE.codeHeading));
  if (face !== null) {
    const code = el(doc, 'p', 'code', ...groups(face.code).map((g) => el(doc, 'span', '', g)));
    code.setAttribute('aria-label', spelled(face.code));
    tag.append(code, el(doc, 'p', 'until', goodUntil(until(face.endsAt))), linkRow(doc, joinLink(origin, face.code)));
  }
  if (line !== null) tag.append(el(doc, 'p', 'until', line));
  tag.append(pb(doc, DEVICE.newCode, () => hands.again(), false, 'again'));
  return tag;
}
