// The front page: the shop seen from the fen causeway at dusk. The door is the way in (Open the shop on a first visit,
// Continue after), the notice board holds the saves, the lantern post's tag is for another device, and Settings is in
// the corner. The lane changes only with the shop's answer, never with the real clock.
import '../counter/counter.css';
import './front.css';
import type { SaveList } from '../api';
import { el } from '../counter/dom';
import { chooseSave } from '../counter/load';
import { applyScale, scaleFor } from '../counter/scale';
import { CounterState } from '../counter/state';
import { PREFS_EVENT } from '../shell/prefs';
import type { Hearing, PageState, StateStack } from '../shell/stack';
import { begin, hasAccount, saves, type Result } from './calls';
import { DeviceSheet } from './device';
import { door, type Entry } from './door';
import { laneFor, type Lane } from './geometry';
import { drawLane, nameBoard, setSince } from './lane';
import { codeFromHash } from './link';
import { failLine, menuFor, type Menu } from './model';
import { navFor, retryPlate, settingsPlate, type Plate } from './plates';
import { SavesSheet } from './saves';
import { SettingsSheet } from './settings';
import { setLaneType } from './sheet';

export class TitleScreen implements PageState {
  trace() { return { screen: 'front' }; }
  readonly covers = true;
  hearing(): Partial<Hearing> {
    return { place: 'outside', weather: null };
  }
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private menu: Menu | null = null;
  private list: SaveList | null = null;
  private account = false;
  private line: string | null = null;
  private entry: Entry | null = null;
  private sheetOpen = false;
  private gone = false;
  private readonly redraw = (): void => this.draw();
  private readonly onHash = (): void => this.arrive();

  constructor(private readonly stack: StateStack) {}

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('lane-layer');
    this.observer = new ResizeObserver(this.redraw);
    this.observer.observe(layer);
    layer.ownerDocument.addEventListener(PREFS_EVENT, this.redraw);
    window.addEventListener('hashchange', this.onHash);
    void layer.ownerDocument.fonts?.ready.then(this.redraw);
    this.draw();
    void this.load();
  }

  exit(): void {
    this.gone = true;
    this.observer?.disconnect();
    this.layer?.ownerDocument.removeEventListener(PREFS_EVENT, this.redraw);
    window.removeEventListener('hashchange', this.onHash);
    this.entry?.cancel();
  }

  /** The shop is open once the shelf has been read; until then the lane is in fog with only Settings to press. */
  private async load(): Promise<void> {
    const [list, me] = await Promise.all([saves(), hasAccount()]);
    if (this.gone || this.entry !== null) return;
    this.apply(list, me.ok && me.value);
    this.draw();
    this.arrive();
  }

  private apply(list: Result<SaveList>, account: boolean): void {
    this.menu = menuFor(list);
    this.list = list.ok ? list.value : null;
    this.account = account || (list.ok && list.value.saves.length > 0);
    this.line = null;
  }

  /** A join link opens the tag with its code filled in, whether the page loaded on it or the address changed under it. */
  private arrive(): void {
    const code = codeFromHash(window.location.hash);
    if (code === null || this.sheetOpen || this.menu === null || this.menu.kind === 'closed') return;
    history.replaceState(null, '', window.location.pathname + window.location.search);
    this.openDevice(code);
  }

  private draw(): void {
    const layer = this.layer;
    if (layer === undefined || this.gone) return;
    const doc = layer.ownerDocument;
    const lane = laneFor(layer.clientWidth, layer.clientHeight);
    applyScale(layer, scaleFor(lane.w, lane.h));
    setLaneType(layer, lane);
    const focused = (doc.activeElement as HTMLElement | null)?.dataset?.['plate'] as Plate | undefined;
    const look = { lit: this.menu?.kind === 'continue', heavyFog: this.menu === null, doorFrame: this.entry?.frame ?? 0 };
    const root = el(doc, 'div', 'lane', ...drawLane(doc, lane, look), nameBoard(doc, lane));
    setSince(root);
    const space = this.controls(doc, lane, root);
    if (this.entry?.inside === true) root.append(el(doc, 'div', 'lane-inside'));
    layer.replaceChildren(root);
    space();
    if (focused !== undefined) this.focus(focused);
  }

  private controls(doc: Document, lane: Lane, root: HTMLElement): () => void {
    const hands = {
      door: () => this.goIn(this.menu?.kind === 'continue' ? this.menu.newest.save_id : null),
      saves: () => this.openSaves(),
      device: () => this.openDevice(null),
      settings: () => this.openSheet(new SettingsSheet(this.stack, () => this.closed('settings'),
        this.menu?.kind === 'continue' ? this.menu.newest.save_id : null)),
      retry: () => void this.retry(),
    };
    root.append(settingsPlate(doc, hands));
    const menu = this.menu;
    const note = menu?.kind === 'closed' ? menu.line : this.line;
    if (note !== null) root.append(this.note(doc, lane, note));
    if (menu === null || this.entry !== null) return () => {};
    if (menu.kind === 'closed') {
      root.append(retryPlate(doc, lane, hands));
      return () => {};
    }
    const { nav, space } = navFor(doc, lane, menu, this.account, hands);
    root.append(nav);
    return space;
  }

  /** One line pinned to the door: why the shop is closed, or why the way in failed. */
  private note(doc: Document, lane: Lane, line: string): HTMLElement {
    const note = el(doc, 'p', 'lane-note', line);
    note.setAttribute('role', 'status');
    note.style.left = `${lane.cx}px`;
    note.style.top = `${lane.base - 28 * lane.s}px`;
    return note;
  }

  private focus(plate: Plate): void {
    this.layer?.querySelector<HTMLElement>(`[data-plate="${plate}"]`)?.focus({ preventScroll: true });
  }

  private openSheet(sheet: PageState): void {
    this.sheetOpen = true;
    this.stack.push(sheet);
  }

  /** A sheet closed: read the shelf again (a save may have gone or come) and put focus back on its plate. */
  private closed(plate: Plate): void {
    this.sheetOpen = false;
    this.focus(plate);
    void this.load().then(() => this.focus(plate));
  }

  private openSaves(): void {
    if (this.list === null) return;
    this.openSheet(new SavesSheet(this.stack, this.list, () => this.closed('saves'), { open: (id) => this.goIn(id) }));
  }

  private openDevice(code: string | null): void {
    const joined = (): void => this.stack.replace(new TitleScreen(this.stack));
    this.openSheet(new DeviceSheet(this.stack, this.account, code, () => this.closed('device'), joined));
  }

  /** The door swings through its four frames while the save is found or made, then the counter loads. */
  private goIn(saveId: number | null): void {
    if (this.entry !== null) return;
    const made = saveId === null ? begin() : Promise.resolve({ ok: true as const, value: { save_id: saveId } });
    this.entry = door(this.redraw, made, (id) => this.enterCounter(id), (why) => {
      this.entry = null;
      this.line = failLine(why);
      this.draw();
    });
    this.draw();
  }

  private enterCounter(saveId: number): void {
    chooseSave(saveId);
    this.stack.replace(new CounterState(this.stack, () => new TitleScreen(this.stack)));
  }

  private async retry(): Promise<void> {
    this.menu = null;
    this.draw();
    await this.load();
  }
}
