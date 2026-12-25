// Where the focus goes when a layer leaves the stack (shell/stack.ts): back to the control it was laid from, or, when a
// redraw has replaced that one, to the control now doing the same job in the layer shown, else its first live one. A layer
// no control laid (a reload, a change of scene) leaves the focus where it is.
export function returnFocus(from: Element | null, shown: HTMLElement | undefined): void {
  if (!from || from === from.ownerDocument.body) return;
  let to = from as HTMLElement;
  if (!to.isConnected) {
    const action = to.dataset['action'];
    const same = action === undefined ? null : shown?.querySelector<HTMLElement>(`[data-action="${action}"]`);
    const next = same ?? shown?.querySelector<HTMLElement>('button:not([aria-disabled])');
    if (!next) return;
    to = next;
  }
  to.focus({ preventScroll: true });
}
