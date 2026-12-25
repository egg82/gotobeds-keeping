// The notice board, close up: every save pinned in number order, so none ever moves, with Open, Remove and a space
// for a new save while there is room. A rate limit or being offline leaves one plain line.
import type { SaveInfo, SaveList } from '../api';
import { el } from '../counter/dom';
import type { StateStack } from '../shell/stack';
import { begin, remove, saves } from './calls';
import { failLine, hasRoom } from './model';
import { JarSheet } from '../jars/sheet';
import { row } from './saves-row';
import { FrontSheet } from './sheet';
import { SAVES } from './text';

export interface SavesHands {
  /** Go in on a save: the lane plays the door. */
  open(saveId: number): void;
}

export class SavesSheet extends FrontSheet {
  trace() { return { screen: 'saves' }; }
  private list: SaveList;
  private line: string | null = null;
  private asking: number | null = null;
  private adding = false;

  constructor(stack: StateStack, first: SaveList, closed: () => void, private readonly hands: SavesHands) {
    super(stack, closed, true);
    this.list = first;
  }

  protected title(): string {
    return SAVES.heading;
  }

  protected fill(doc: Document, body: HTMLElement): void {
    const rowHands = {
      open: (save: SaveInfo) => this.goIn(save.save_id),
      ask: (save: SaveInfo) => this.ask(save.save_id, '.asking .keep'),
      keep: () => this.ask(null, `[data-save="${this.asking}"]`),
      remove: (save: SaveInfo) => void this.removeSave(save),
    };
    const board = el(doc, 'ul', 'pins');
    board.setAttribute('aria-label', SAVES.heading);
    const sorted = [...this.list.saves].sort((a, b) => a.number - b.number);
    for (const save of sorted) board.append(row(doc, save, save.save_id === this.asking, rowHands));
    if (hasRoom(this.list)) {
      const add = el(doc, 'button', 'pinned add', SAVES.add);
      add.type = 'button';
      add.addEventListener('click', () => void this.add());
      board.append(el(doc, 'li', 'add-slot', add));
    }
    const jars = el(doc, 'button', 'pb jars-open', SAVES.jars);
    jars.type = 'button';
    jars.addEventListener('click', () => this.stack.push(new JarSheet(this.stack)));
    body.append(board, jars);
    if (this.line !== null) body.append(el(doc, 'p', 'slipline', this.line));
  }

  private goIn(saveId: number): void {
    this.stack.remove(this);
    this.hands.open(saveId);
  }

  private ask(saveId: number | null, focus?: string): void {
    this.asking = saveId;
    this.redraw(focus);
  }

  private async reload(): Promise<void> {
    const list = await saves();
    if (this.gone) return;
    this.line = list.ok ? null : failLine(list.why);
    if (list.ok) this.list = list.value;
    if (list.ok && list.value.saves.length === 0) {
      this.stack.remove(this); // nothing left to pin: the lane reads the shelf again and goes cold
      return;
    }
    this.redraw();
  }

  private async add(): Promise<void> {
    if (this.adding) return;
    this.adding = true;
    const made = await begin();
    this.adding = false;
    if (this.gone) return;
    if (made.ok) return this.goIn(made.value.save_id);
    if (made.why === 'over') return this.reload(); // another tab filled the board: show it as it is
    this.line = failLine(made.why);
    this.redraw();
  }

  private async removeSave(save: SaveInfo): Promise<void> {
    const gone = await remove(save.save_id);
    if (this.gone) return;
    this.asking = null;
    if (gone.ok || gone.why === 'gone') return this.reload();
    this.line = failLine(gone.why);
    this.redraw();
  }
}
