// The base of the three front screens: a covering layer scaled by whole numbers like the counter's, redrawn from one
// `draw` call, with Escape as a way back where a screen has one.
import '../counter/counter.css';
import './front.css';
import { el } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import type { PageState } from '../shell/stack';

export abstract class Screen implements PageState {
  readonly covers = true;
  protected layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('front-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.onKey = (e) => {
      if (e.key === 'Escape') this.back();
    };
    layer.ownerDocument.addEventListener('keydown', this.onKey);
    this.start(layer.ownerDocument);
  }

  exit(): void {
    this.observer?.disconnect();
    if (this.onKey !== undefined) this.layer?.ownerDocument.removeEventListener('keydown', this.onKey);
    this.leave();
  }

  /** Draws the first frame and starts whatever the screen loads. */
  protected abstract start(doc: Document): void;

  /** Escape: a screen with somewhere to go back to goes there. */
  protected back(): void {}

  /** The screen's layer is being removed. */
  protected leave(): void {}

  protected show(room: HTMLElement): void {
    this.layer?.replaceChildren(room);
  }
}

/** A button in the counter's `.obj` frame. */
export function button(doc: Document, className: string, onTap: () => void, ...children: (Node | string)[]): HTMLButtonElement {
  const b = el(doc, 'button', `obj ${className}`.trim(), ...children);
  b.type = 'button';
  b.addEventListener('click', onTap);
  return b;
}
