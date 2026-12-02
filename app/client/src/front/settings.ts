// Settings, from the corner plate: text size, font, motion and sound, each applied the moment it is pressed and shown on a
// counter line at the top. Kept by this browser (shell/prefs.ts). Credits is a page inside the sheet. "Introduce the shop"
// belongs to the save the door opens: the row shows that save's switch and turns it with `introduce_shop`, and the browser
// keeps the choice for the next new save.
import { getState, postCommand } from '../api';
import { el } from '../counter/dom';
import { CHOICES, choose, currentPrefs, type Prefs, type Setting } from '../shell/prefs';
import type { StateStack } from '../shell/stack';
import { FrontSheet, pb } from './sheet';
import { CREDITS, SAMPLE, SETTINGS } from './text';

const ROWS: readonly Setting[] = ['size', 'font', 'motion', 'sound', 'volume', 'introduce'];

export class SettingsSheet extends FrontSheet {
  trace() { return { screen: 'settings' }; }
  private credits = false;
  private prefs: Prefs = currentPrefs();

  /** `save`: the save the door opens, whose switch the "Introduce the shop" row shows and turns; null with none. */
  constructor(stack: StateStack, closed: () => void, private readonly save: number | null = null) {
    super(stack, closed);
    if (save !== null) void this.readSave(save);
  }

  /** The save's own switch, once its state comes back; the browser's choice until then, or if it cannot be read. */
  private async readSave(save: number): Promise<void> {
    const state = await getState(save);
    if (!state.ok) return;
    this.prefs = { ...this.prefs, introduce: state.value.introductions.on ? 'on' : 'off' };
    this.redraw();
  }

  protected title(): string {
    return this.credits ? SETTINGS.credits : SETTINGS.heading;
  }

  protected back(): void {
    if (!this.credits) return super.back();
    this.credits = false;
    this.redraw('.to-credits');
  }

  protected fill(doc: Document, body: HTMLElement): void {
    if (this.credits) {
      const list = el(doc, 'dl', 'credits');
      for (const [what, who] of CREDITS) list.append(el(doc, 'dt', '', what), el(doc, 'dd', '', who));
      body.append(list);
      return;
    }
    const sample = el(doc, 'p', 'lane-sample', el(doc, 'span', 'who', SAMPLE.who), SAMPLE.line);
    sample.setAttribute('aria-hidden', 'true');
    body.append(sample, ...ROWS.map((setting) => this.row(doc, setting)));
    body.append(el(doc, 'div', 'foot', pb(doc, SETTINGS.credits, () => this.openCredits(), false, 'to-credits')));
  }

  private row(doc: Document, setting: Setting): HTMLElement {
    const set = el(doc, 'fieldset', 'lane-set', el(doc, 'legend', '', SETTINGS[setting]));
    const choices = el(doc, 'div', 'choices');
    for (const value of CHOICES[setting]) {
      const b = pb(doc, SETTINGS[value], () => this.pick(setting, value), false, `set-${setting}-${value}`);
      b.setAttribute('aria-pressed', String(this.prefs[setting] === value));
      choices.append(b);
    }
    set.append(choices);
    return set;
  }

  private pick(setting: Setting, value: string): void {
    const was = this.prefs.introduce;
    this.prefs = choose(document.documentElement, setting, value as Prefs[typeof setting]);
    this.redraw(`.set-${setting}-${value}`);
    if (setting === 'introduce' && value !== was && this.save !== null) void this.turn(this.save, value === 'on');
  }

  private async turn(save: number, on: boolean): Promise<void> {
    const state = await getState(save);
    if (state.ok && state.value.introductions.on !== on) await postCommand(save, state.value.commands, 'introduce_shop', { on });
  }

  private openCredits(): void {
    this.credits = true;
    this.redraw();
  }
}
