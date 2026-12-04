// A night's working laid over the back room as a page state: it takes the screen alone (docs/decisions.md, "Minigames
// teach by trying, not by text"). What every working's surface shares lives here: the scaled layer, Escape to leave, a
// redraw that keeps focus where it was, the one command that commits, and handing the room the server's answer, held
// first for a walk-through when the working has one, and keeping the pencilled plan in the save's place while it can
// still change. A working supplies its surface and its plan.
import '../threading/threading.css';
import '../counter/counter.css';
import '../counter/talk/talk.css';
import { postCommand, type Outcome, type Screen } from '../api';
import { refuse } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import type { Hearing, PageState, StateStack } from '../shell/stack';

/** The server's answer to the commit (played or stale), or null when the player left without committing. */
export type Done = (outcome: Outcome | null) => void;

/** What a reload found pencilled on a working's surface, by the shape of its plan; each surface reads its own. */
export interface Plans {
  ring?: { ring: readonly (string | null)[]; picked: string | null };
  list?: readonly string[];
  burn?: { light: string | null; wet: string | null; cut: string | null };
}

/** `list` when every id in it is one of `ids`, it is no longer than `most` and, if `once`, names each id once; else none. */
export function keptList(list: readonly string[] | undefined, ids: readonly string[], most: number, once: boolean): string[] {
  const fits = list !== undefined && list.length <= most && list.every((id) => ids.includes(id))
    && (!once || new Set(list).size === list.length);
  return fits ? [...list] : [];
}

export interface Leave {
  /** Leave without committing (the pencilled plan is dropped). */
  back(): void;
  /** Back to the room after a working walked through. */
  done(): void;
  /** A guided First runs: there is no leaving it half done. */
  firstRuns: boolean;
}

export abstract class WorkingState implements PageState {
  readonly covers = true;
  hearing(): Partial<Hearing> {
    return { place: 'back' };
  }
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  /** A working waiting on its walk-through: the server's answer, held until the player goes back. */
  protected held: Outcome | null = null;
  protected sending = false;

  constructor(protected readonly stack: StateStack, private readonly onDone: Done) {}

  /** A guided First runs: Escape and Back do nothing until it is done. */
  protected abstract get firstRuns(): boolean;
  /** A played commit waits on the case's walk-through before going back to the room. */
  protected abstract get walks(): boolean;
  /** The surface drawn whole from the plan as it stands. */
  protected abstract surface(doc: Document, walking: boolean, leave: Leave): HTMLElement;
  /** The plan as it stands, for the place. */
  protected abstract plan(): Screen;

  /** Committed and played, waiting on the walk-through: what the room's table reads is what the commit said. */
  get walking(): boolean {
    return this.held?.kind === 'played';
  }

  /** The plan while it can still change; nothing once committed, when a reload comes back to the room. */
  keep(): Screen | null {
    return this.held === null ? this.plan() : null;
  }

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('threading-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.onKey = (e) => { if (e.key === 'Escape' && !this.firstRuns && this.held === null) this.leave(); };
    layer.ownerDocument.addEventListener('keydown', this.onKey);
    this.draw('');
  }

  exit(): void {
    this.observer?.disconnect();
    if (this.onKey !== undefined) this.layer?.ownerDocument.removeEventListener('keydown', this.onKey);
  }

  /** Draws the surface whole, and puts focus back on the control it was on (else the glowing one). */
  protected draw(focusKey: string): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const leave = { back: () => this.leave(), done: () => this.finish(), firstRuns: this.firstRuns };
    const rulesOpen = layer.querySelector<HTMLDetailsElement>('details.rules')?.open ?? false;
    const surface = this.surface(layer.ownerDocument, this.held !== null, leave);
    layer.replaceChildren(surface);
    const rules = surface.querySelector<HTMLDetailsElement>('details.rules');
    if (rules !== null) rules.open = rulesOpen;
    const again = focusKey === '' ? null : surface.querySelector<HTMLElement>(`[data-key="${focusKey}"]`);
    (surface.querySelector<HTMLElement>('.target') ?? again ?? surface.querySelector<HTMLElement>('button'))?.focus();
    this.stack.kept();
  }

  /** Sends the working's one command. Refused or unreachable: the control shakes and the plan stays for another try. */
  protected async commit(control: HTMLElement, save: { saveId: number; commands: number }, kind: string,
    payload: Record<string, string | readonly string[] | null>): Promise<void> {
    if (this.sending) return;
    this.sending = true;
    const outcome = await postCommand(save.saveId, save.commands, kind, payload);
    this.sending = false;
    if (outcome.kind === 'refused' || outcome.kind === 'down') {
      refuse(control);
      return;
    }
    this.held = outcome;
    if (outcome.kind === 'played' && this.walks) this.draw('');
    else this.finish();
  }

  /** Back to the room without committing: the pencilled plan is dropped. */
  protected leave(): void {
    this.stack.pop();
    this.onDone(null);
  }

  /** Back to the room, handing it what the server answered. */
  protected finish(): void {
    const outcome = this.held;
    if (outcome === null) return;
    this.stack.pop();
    this.onDone(outcome);
  }
}
