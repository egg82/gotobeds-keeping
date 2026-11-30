// The first state on the stack until the game's own screens exist: the title, and whether the API answers.
import { health } from './api';
import type { PageState } from './shell/stack';

export class FrontState implements PageState {
  readonly covers = true;

  enter(layer: HTMLElement): void {
    const title = layer.ownerDocument.createElement('h1');
    title.textContent = "Gotobed's Keeping";
    const status = layer.ownerDocument.createElement('p');
    status.className = 'status';
    layer.append(title, status);
    void health().then((found) => {
      status.textContent = found ? `build ${found.version.slice(0, 8)}` : 'The shop is closed for now.';
    });
  }

  exit(): void {}
}
