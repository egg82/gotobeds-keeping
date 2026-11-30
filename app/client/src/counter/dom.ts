// Tiny element builder so the drawing modules read as structure.
type Child = Node | string;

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
