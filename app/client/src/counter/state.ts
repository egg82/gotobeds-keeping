// The counter as the first page state: draws the room from the API, scaled by whole numbers to its layer.
import './counter.css';
import type { PageState, StateStack } from '../shell/stack';
import { CalendarSheet } from './sheet';
import { drawCounter } from './scene';
import { el } from './dom';
import { loadCounter, openShop, type Loaded } from './load';
import { applyScale, scaleFor } from './scale';
import type { Counter } from './facts';

export class CounterState implements PageState {
  readonly covers = true;
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private counter: Counter | null = null;

  constructor(private readonly stack: StateStack) {}

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('counter-layer');
    this.observer = new ResizeObserver(() => this.fit());
    this.observer.observe(layer);
    this.fit();
    void loadCounter().then((loaded) => this.draw(loaded));
  }

  exit(): void {
    this.observer?.disconnect();
  }

  private fit(): void {
    const layer = this.layer;
    if (layer === undefined) return;
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
  }

  private draw(loaded: Loaded): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const doc = layer.ownerDocument;
    this.counter = loaded.kind === 'counter' ? loaded.counter : null;
    const room = drawCounter(doc, this.counter, { openCalendar: () => this.stack.push(new CalendarSheet(this.stack, this.counter)) });
    if (loaded.kind === 'closed') room.querySelector('.surface')?.append(notice(doc, 'The shop is closed for now.'));
    if (loaded.kind === 'no-save') room.querySelector('.surface')?.append(this.openButton(doc));
    layer.replaceChildren(room);
  }

  private openButton(doc: Document): HTMLElement {
    const button = el(doc, 'button', 'open-shop', 'Open the shop');
    button.type = 'button';
    button.addEventListener('click', () => {
      button.disabled = true;
      void openShop().then((loaded) => this.draw(loaded));
    });
    return button;
  }
}

function notice(doc: Document, words: string): HTMLElement {
  return el(doc, 'p', 'notice', words);
}
