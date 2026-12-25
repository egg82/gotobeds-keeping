// A sheet laid over the lane (the saves board, the other-device tag, settings): a dialog with its heading and Back,
// over a veil that leaves the lane showing. Escape goes back. Focus moves to the heading when it opens and returns to
// the plate that opened it when it closes.
import { el } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import type { PageState, StateStack } from '../shell/stack';
import { laneFor, type Lane } from './geometry';
import { SHEET } from './text';

/** The lane's type size for a layer: whole art pixels make the step, the player's text size multiplies it. */
export function setLaneType(layer: HTMLElement, lane: Lane): void {
  layer.style.setProperty('--fs', `${Math.max(14, Math.round(lane.s * 4.6))}px`);
  layer.style.setProperty('--nfs', `${Math.max(12, Math.round(lane.s * 4.4))}px`);
  layer.dataset['lane'] = lane.tall ? 'tall' : 'wide';
}

let sheets = 0;

export abstract class FrontSheet implements PageState {
  readonly covers = false;
  protected doc: Document | undefined;
  /** Set once the sheet has left the stack: an answer arriving after that changes nothing. */
  protected gone = false;
  private body: HTMLElement | undefined;
  private heading: HTMLElement | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private observer: ResizeObserver | undefined;
  private readonly id = `sheet-${++sheets}`;

  /** `closed` runs once the sheet is gone, so the lane can redraw and focus the plate that opened it. */
  constructor(protected readonly stack: StateStack, private readonly closed: () => void, private readonly wood = false) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.doc = doc;
    layer.classList.add('lane-sheet-layer');
    const fit = (): void => {
      applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
      setLaneType(layer, laneFor(layer.clientWidth, layer.clientHeight));
    };
    this.observer = new ResizeObserver(fit);
    this.observer.observe(layer);
    fit();
    this.heading = el(doc, 'h2', '', this.title());
    this.heading.id = this.id;
    this.heading.tabIndex = -1;
    const back = el(doc, 'button', 'pb close', SHEET.back);
    back.type = 'button';
    back.addEventListener('click', () => this.back());
    this.body = el(doc, 'div', 'lane-sheet-body');
    const sheet = el(doc, 'section', `lane-sheet${this.wood ? ' wood' : ''}`, el(doc, 'div', 'lane-sheet-head', this.heading, back), this.body);
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-modal', 'true');
    sheet.setAttribute('aria-labelledby', this.id);
    layer.append(sheet);
    this.onKey = (e) => {
      if (e.key === 'Escape' && this.stack.top() === this) { // a sheet laid over this one (the jar shelf) closes first
        e.preventDefault();
        this.back();
      }
    };
    doc.addEventListener('keydown', this.onKey);
    this.redraw();
    this.heading.focus({ preventScroll: true });
    this.start();
  }

  exit(): void {
    this.gone = true;
    if (this.onKey !== undefined) this.doc?.removeEventListener('keydown', this.onKey);
    this.observer?.disconnect();
    this.leave();
    this.closed();
  }

  /** The heading, read again on each redraw (credits inside settings changes it). */
  protected abstract title(): string;

  /** Fills the sheet's body; called on every redraw. */
  protected abstract fill(doc: Document, body: HTMLElement): void;

  /** Starts whatever the sheet loads, after its first frame. */
  protected start(): void {}

  protected leave(): void {}

  /** Back and Escape: close the sheet (a page inside it may step back first). */
  protected back(): void {
    this.stack.pop();
  }

  /** Redraws the body. `focus` names an element to focus afterwards, or the heading when the title changed. */
  protected redraw(focus?: string): void {
    const doc = this.doc;
    if (doc === undefined || this.body === undefined || this.heading === undefined) return;
    const title = this.title();
    const retitled = this.heading.textContent !== title;
    this.heading.textContent = title;
    // A field or slider in use is found again by its class, with its caret; buttons name their own target.
    const active = doc.activeElement;
    const held = active?.tagName === 'INPUT' && this.body.contains(active) ? active as HTMLInputElement : null;
    const kept = held === null ? undefined : `input.${held.className.trim().split(/\s+/).join('.')}`;
    const caret = held?.selectionStart ?? null;
    this.body.replaceChildren();
    this.fill(doc, this.body);
    const wanted = focus ?? kept;
    const target = wanted === undefined ? null : this.body.querySelector<HTMLElement>(wanted);
    if (target !== null) {
      target.focus({ preventScroll: true });
      if (caret !== null && focus === undefined) (target as HTMLInputElement).setSelectionRange(caret, caret);
    } else if (retitled) this.heading.focus({ preventScroll: true });
  }
}

/** A button in the sheet's paper frame; `strong` is the one that commits, in ink. */
export function pb(doc: Document, label: string, onTap: () => void, strong = false, className = ''): HTMLButtonElement {
  const b = el(doc, 'button', `pb${strong ? ' strong' : ''}${className === '' ? '' : ` ${className}`}`, label);
  b.type = 'button';
  b.addEventListener('click', onTap);
  return b;
}
