// A night's working laid over the back room as a page state: it takes the screen alone (docs/decisions/teaching.md,
// "Minigames teach by trying, not by text"). What every working's surface shares lives here: the scaled layer, Escape
// to leave, a redraw that keeps focus where it was, the one command that commits, and handing the room the server's
// answer, held first for a walk-through when the working has one, and keeping the pencilled plan in the save's place
// while it can still change. A working supplies its surface and its plan.
import '../threading/threading.css';
import '../counter/counter.css';
import '../counter/talk/talk.css';
import { postCommand, type Outcome, type Screen, type UnthreadingView } from '../api';
import { refuse } from '../counter/dom';
import { sayFailed } from '../counter/failed';
import { applyScale, scaleFor } from '../counter/scale';
import type { Hearing, PageState, StateStack } from '../shell/stack';

/** The server's answer to the commit (played or stale), or null when the player left without committing. */
export type Done = (outcome: Outcome | null) => void;

/** What a reload found pencilled on a working's surface, by the shape of its plan; each surface reads its own. */
export interface Plans {
  ring?: { ring: readonly (string | null)[]; picked: string | null };
  list?: readonly string[];
  burn?: { light: string | null; wet: string | null; cut: string | null };
  /** The commit was played and its walk-through open; a releasing's keeping as it hung before the commit. */
  walked?: { unthreading: UnthreadingView | null };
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
  /** A guided First runs: the draws leave out Undo and Start again. */
  firstRuns: boolean;
}

export abstract class WorkingState implements PageState {
  readonly covers = true;
  hearing(): Partial<Hearing> {
    return { place: 'back' };
  }
  protected layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  /** A working waiting on its walk-through: the server's answer, held until the player goes back. */
  protected held: Outcome | null = null;
  protected sending = false;
  /** The player went back while the commit was out: its answer goes straight to the room. */
  private left = false;

  /** `walked`: a reload found this working's commit played and its walk-through open, with no answer to hand back. */
  constructor(protected readonly stack: StateStack, private readonly onDone: Done, private readonly walked = false) {}

  /** A guided First runs: its steps are the only plan controls that act. */
  protected abstract get firstRuns(): boolean;
  /** A played commit waits on the case's walk-through before going back to the room. */
  protected abstract get walks(): boolean;
  /** The surface drawn whole from the plan as it stands. */
  protected abstract surface(doc: Document, walking: boolean, leave: Leave): HTMLElement;
  /** The plan as it stands, for the place, `walked` once its commit is played and the walk-through is open. */
  protected abstract plan(walked: boolean): Screen;

  /** Committed and played, waiting on the walk-through: what the room's table reads is what the commit said. */
  get walking(): boolean {
    return this.held?.kind === 'played' || this.walked;
  }

  /** The plan is committed, or was when a reload found the walk-through open: it no longer changes. */
  protected get locked(): boolean {
    return this.held !== null || this.walked;
  }

  /** The plan, and once committed and played its walk-through, which a reload opens again over the room. */
  keep(): Screen | null {
    return this.walking || this.held === null ? this.plan(this.walking) : null;
  }

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('threading-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.onKey = (e) => { if (e.key === 'Escape' && !this.locked) this.leave(); };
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
    const surface = this.surface(layer.ownerDocument, this.locked, leave);
    layer.replaceChildren(surface);
    const rules = surface.querySelector<HTMLDetailsElement>('details.rules');
    if (rules !== null) rules.open = rulesOpen;
    const again = focusKey === '' ? null : surface.querySelector<HTMLElement>(`[data-key="${focusKey}"]`);
    (surface.querySelector<HTMLElement>('.target') ?? again ?? surface.querySelector<HTMLElement>('button'))?.focus();
    this.stack.kept();
  }

  /** Sends the working's one command. Refused or unreachable: the control shakes and the plan stays for another try; a server error says so and keeps the plan. */
  protected async commit(control: HTMLElement, save: { saveId: number; commands: number }, kind: string,
    payload: Record<string, string | readonly string[] | null>): Promise<void> {
    if (this.sending) return;
    this.sending = true;
    const outcome = await postCommand(save.saveId, save.commands, kind, payload);
    this.sending = false;
    if (this.left) return this.onDone(outcome);
    if (outcome.kind === 'refused') return this.refused(control, outcome);
    if (outcome.kind === 'failed') {
      if (this.layer !== undefined) sayFailed(this.layer);
      return;
    }
    if (outcome.kind === 'down') {
      refuse(control);
      return;
    }
    this.held = outcome;
    if (outcome.kind === 'played' && this.walks) this.draw('');
    else this.finish();
  }

  /** The server refused the commit: the control shakes and the plan stays for another try. */
  protected refused(control: HTMLElement, _outcome: Extract<Outcome, { kind: 'refused' }>): void {
    refuse(control);
  }

  /** Back to the room without committing: the pencilled plan is dropped. */
  protected leave(): void {
    this.left = true;
    this.stack.remove(this);
    this.onDone(null);
  }

  /** Back to the room, handing it what the server answered; after a walk-through a reload opened, nothing, since the
   * room was drawn from the save after the commit. */
  protected finish(): void {
    const outcome = this.held;
    if (outcome === null && !this.walked) return;
    this.stack.remove(this);
    this.onDone(outcome);
  }
}
