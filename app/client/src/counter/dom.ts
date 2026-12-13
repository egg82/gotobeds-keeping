// Tiny element builder so the drawing modules read as structure.
import { traceRefused } from '../telemetry';

export type Child = Node | string;

export function el<K extends keyof HTMLElementTagNameMap>(
  doc: Document, tag: K, className = '', ...children: Child[]
): HTMLElementTagNameMap[K] {
  const node = doc.createElement(tag);
  if (className !== '') node.className = className;
  node.append(...children);
  return node;
}

export function text(doc: Document, tag: 'span' | 'b' | 'p', className: string, content: string): HTMLElement {
  return el(doc, tag, className, content);
}

/** A tap on something that cannot act: it shakes, and says nothing. */
export function refuse(button: HTMLElement): void {
  button.classList.remove('refused');
  void button.offsetWidth;
  button.classList.add('refused');
  traceRefused(button);
}

/** A glyph or badge on a control that its accessible name already says in words, kept from the screen reader. */
export function hidden(doc: Document, className: string, text: string): HTMLSpanElement {
  const node = el(doc, 'span', className, text);
  node.setAttribute('aria-hidden', 'true');
  return node;
}

/** A button the rules cannot honour now: it stays on screen, marked disabled, and answers a tap with a shake. */
export function inert(doc: Document, className: string, ...children: Child[]): HTMLButtonElement {
  const button = el(doc, 'button', className, ...children);
  button.type = 'button';
  button.setAttribute('aria-disabled', 'true');
  button.addEventListener('click', () => refuse(button));
  return button;
}
