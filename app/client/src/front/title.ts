// The title: the shop's front, with the way in. A first visit begins a first save; after that the newest save
// continues, the shelf lists them all, and "I have a code" brings saves from another device.
import { chooseSave } from '../counter/load';
import { CounterState } from '../counter/state';
import { el } from '../counter/dom';
import type { StateStack } from '../shell/stack';
import { begin, saves } from './calls';
import { DeviceScreen } from './device';
import { codeFromHash } from './link';
import { failLine, menuFor, slipOf, type Menu } from './model';
import { SavesScreen } from './saves';
import { piece, scene, sign } from './scene';
import { Screen, button } from './stage';
import { NAME, TITLE } from './text';

export class TitleScreen extends Screen {
  private doc: Document | undefined;
  private line: string | null = null;
  private menu: Menu | null = null;
  private doorOpen = false;
  private gone = false;
  private readonly onHash = (): void => this.arrive();

  constructor(private readonly stack: StateStack) {
    super();
  }

  protected start(doc: Document): void {
    this.doc = doc;
    window.addEventListener('hashchange', this.onHash);
    this.draw();
    void this.load();
  }

  /** The shop is open when the shelf has been read; until then only the sign and the candle show. */
  private async load(): Promise<void> {
    const list = await saves();
    if (this.gone) return;
    this.menu = menuFor(list);
    this.line = this.menu.kind === 'closed' ? this.menu.line : null;
    this.draw();
    this.arrive();
  }

  /** A join link opens the door with its code filled in, whether the page loaded on it or the address changed under it. */
  private arrive(): void {
    const code = codeFromHash(window.location.hash);
    if (code === null || this.doorOpen || this.menu === null || this.menu.kind === 'closed') return;
    history.replaceState(null, '', window.location.pathname + window.location.search);
    this.openDevice(code);
  }

  protected leave(): void {
    this.gone = true;
    window.removeEventListener('hashchange', this.onHash);
  }

  private openDevice(code: string | null): void {
    this.doorOpen = true;
    const hands = { left: () => { this.doorOpen = false; void this.load(); }, joined: () => this.stack.replace(new TitleScreen(this.stack)) };
    this.stack.push(new DeviceScreen(this.stack, code, hands));
  }

  private draw(): void {
    const doc = this.doc;
    if (doc === undefined) return;
    const parts: HTMLElement[] = [sign(doc, NAME)];
    if (this.menu !== null) parts.push(this.menuNode(doc, this.menu));
    if (this.line !== null) parts.push(el(doc, 'p', 'front-note', this.line));
    this.show(scene(doc, el(doc, 'div', 'title-center', ...parts), 'full'));
  }

  private menuNode(doc: Document, menu: Menu): HTMLElement {
    const nav = el(doc, 'nav', 'menu');
    nav.setAttribute('aria-label', NAME);
    if (menu.kind === 'closed') {
      nav.append(button(doc, '', () => void this.retry(), el(doc, 'span', 'label', TITLE.retry)));
      return nav;
    }
    const door = (): HTMLElement => piece(doc, 'props', 'door', 'var(--su)', 'grade');
    if (menu.kind === 'begin') {
      nav.append(button(doc, 'first', () => void this.beginShop(), door(), el(doc, 'span', 'label', TITLE.begin)));
    } else {
      const slip = slipOf(menu.newest);
      const sub = [slip.date ?? slip.number, slip.place].filter((p) => p !== null).join(' · ');
      const label = el(doc, 'span', 'label', TITLE.continue, el(doc, 'span', 'sub', sub));
      nav.append(button(doc, 'first', () => this.enterCounter(menu.newest.save_id), door(), label));
      const shelf = button(doc, '', () => this.stack.push(new SavesScreen(this.stack, () => void this.load(), (id) => this.enterCounter(id))), piece(doc, 'icons', 'book', 'var(--su)', 'icon grade'), el(doc, 'span', 'label', TITLE.saves), el(doc, 'span', 'count', String(menu.count)));
      shelf.setAttribute('aria-label', `${TITLE.saves}, ${menu.count}`);
      nav.append(shelf);
    }
    nav.append(button(doc, '', () => this.openDevice(null), piece(doc, 'icons', 'note', 'var(--su)', 'icon grade'), el(doc, 'span', 'label', TITLE.code)));
    return nav;
  }

  private enterCounter(saveId: number): void {
    chooseSave(saveId);
    this.stack.replace(new CounterState(this.stack, () => new TitleScreen(this.stack)));
  }

  private async beginShop(): Promise<void> {
    const made = await begin();
    if (made.ok) return this.enterCounter(made.value.save_id);
    this.line = failLine(made.why);
    this.draw();
  }

  private async retry(): Promise<void> {
    this.line = null;
    this.menu = null;
    this.draw();
    await this.load();
  }
}
