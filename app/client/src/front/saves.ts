// The saves shelf: every save by its number and in-game date, with open, new and remove. A rate limit or being
// offline leaves one plain line; a save with no readable summary shows its number alone.
import type { SaveInfo, SaveList } from '../api';
import { chooseSave } from '../counter/load';
import { CounterState } from '../counter/state';
import { el } from '../counter/dom';
import type { StateStack } from '../shell/stack';
import { begin, remove, saves } from './calls';
import { failLine, hasRoom } from './model';
import { row } from './saves-row';
import { piece, scene, sign } from './scene';
import { Screen, button } from './stage';
import { SAVES } from './text';

export class SavesScreen extends Screen {
  private doc: Document | undefined;
  private list: SaveList | null = null;
  private line: string | null = null;
  private asking: number | null = null;

  constructor(private readonly stack: StateStack, private readonly onLeave: () => void) {
    super();
  }

  protected start(doc: Document): void {
    this.doc = doc;
    this.draw();
    void this.reload();
  }

  protected back(): void {
    this.stack.pop();
  }

  protected leave(): void {
    this.onLeave();
  }

  private async reload(): Promise<void> {
    const list = await saves();
    if (list.ok) this.list = list.value;
    this.line = list.ok ? null : failLine(list.why);
    this.draw();
  }

  private draw(): void {
    const doc = this.doc;
    if (doc === undefined) return;
    const center = el(doc, 'div', 'saves-center', sign(doc, SAVES.heading, true));
    if (this.list !== null) center.append(this.board(doc, this.list));
    if (this.line !== null) center.append(el(doc, 'p', 'front-note', this.line));
    center.append(el(doc, 'div', 'menu', button(doc, 'back', () => this.stack.pop(), SAVES.back)));
    this.show(scene(doc, center, 'slim'));
    this.layer?.querySelector<HTMLElement>('.keep')?.focus();
  }

  private board(doc: Document, list: SaveList): HTMLElement {
    const hands = {
      open: (save: SaveInfo) => this.enterCounter(save.save_id),
      ask: (save: SaveInfo) => this.ask(save.save_id),
      keep: () => this.ask(null),
      remove: (save: SaveInfo) => void this.removeSave(save),
    };
    const board = el(doc, 'ul', 'shelf-board');
    board.setAttribute('aria-label', SAVES.heading);
    board.style.listStyle = 'none';
    board.style.margin = '0';
    board.style.padding = '0';
    for (const save of list.saves) board.append(row(doc, save, save.save_id === this.asking, hands));
    if (list.saves.length === 0) board.append(el(doc, 'li', 'front-note', SAVES.none));
    if (hasRoom(list)) board.append(this.addSlot(doc));
    return board;
  }

  private addSlot(doc: Document): HTMLElement {
    const slot = button(doc, 'add-slot', () => void this.add(), piece(doc, 'icons', 'feather', 'var(--su)', 'icon grade'), el(doc, 'span', 'plus', SAVES.add));
    return el(doc, 'li', 'ledger-row add', slot);
  }

  private ask(saveId: number | null): void {
    this.asking = saveId;
    this.draw();
  }

  private enterCounter(saveId: number): void {
    chooseSave(saveId);
    this.stack.replace(new CounterState(this.stack));
  }

  private async add(): Promise<void> {
    const made = await begin();
    if (made.ok) return this.enterCounter(made.value.save_id);
    if (made.why === 'over') return this.reload(); // another tab filled the shelf: show it as it is
    this.line = failLine(made.why);
    this.draw();
  }

  private async removeSave(save: SaveInfo): Promise<void> {
    const gone = await remove(save.save_id);
    this.asking = null;
    if (gone.ok || gone.why === 'gone') return this.reload();
    this.line = failLine(gone.why);
    this.draw();
  }
}
