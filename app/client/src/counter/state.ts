// The counter as the first page state: draws the room from the API, scaled by whole numbers to its layer.
import './counter.css';
import type { PageState } from '../shell/stack';
import { drawCounter } from './scene';
import { el } from './dom';
import { loadCounter, openShop, type Loaded } from './load';
import { scaleFor } from './scale';

export class CounterState implements PageState {
  readonly covers = true;
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;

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
    const scale = scaleFor(layer.clientWidth, layer.clientHeight);
    layer.style.setProperty('--u', String(scale.u));
    layer.style.setProperty('--wu', String(scale.wu));
    layer.style.setProperty('--su', String(scale.su));
    layer.dataset['layout'] = scale.layout;
  }

  private draw(loaded: Loaded): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const doc = layer.ownerDocument;
    const room = drawCounter(doc, loaded.kind === 'counter' ? loaded.counter : null);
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
