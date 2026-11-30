// The page shell's pushdown state stack (docs/systems.md, "Page shell"): the counter, the back room, a minigame's work
// surface, a sheet. Each state draws into its own layer; pushing one lays a layer on top and popping removes it, so
// what lay beneath comes back as it was. A state that `covers` takes the surface alone and hides the layers beneath.

export interface PageState {
  /** Hide the layers beneath while this state is on top (a minigame's work surface); a sheet leaves them showing. */
  readonly covers: boolean;
  /** Draws the state into its own empty layer. */
  enter(layer: HTMLElement): void;
  /** Called once as the state's layer is removed. */
  exit(): void;
}

interface Entry {
  state: PageState;
  layer: HTMLElement;
}

export class StateStack {
  private readonly entries: Entry[] = [];

  constructor(private readonly root: HTMLElement) {}

  get depth(): number {
    return this.entries.length;
  }

  top(): PageState | undefined {
    return this.entries.at(-1)?.state;
  }

  push(state: PageState): void {
    const layer = this.root.ownerDocument.createElement('section');
    layer.className = 'layer';
    this.root.append(layer);
    this.entries.push({ state, layer });
    state.enter(layer);
    this.showTopmost();
  }

  pop(): PageState | undefined {
    const entry = this.entries.pop();
    if (entry === undefined) return undefined;
    entry.state.exit();
    entry.layer.remove();
    this.showTopmost();
    return entry.state;
  }

  /** Pops every state, then pushes `state`: a change of scene rather than an overlay. */
  replace(state: PageState): void {
    while (this.entries.length > 0) this.pop();
    this.push(state);
  }

  private showTopmost(): void {
    let hidden = false;
    for (let i = this.entries.length - 1; i >= 0; i--) {
      const entry = this.entries[i]!;
      entry.layer.hidden = hidden;
      hidden ||= entry.state.covers;
    }
  }
}
