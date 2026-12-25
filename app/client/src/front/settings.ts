// Settings, from the corner plate: text size, font, motion, sound and volume, each applied the moment it is pressed and shown on a
// counter line at the top. Kept by this browser (shell/prefs.ts). Credits is a page inside the sheet. "Introduce the shop"
// belongs to the save the door opens: the row shows that save's switch and turns it with `introduce_shop`, and the browser
// keeps the choice for the next new save.
import { getState, postCommand } from '../api';
import { el } from '../counter/dom';
import { CHOICES, choose, currentPrefs, LEVEL_MAX, LEVELS, type Level, type Prefs, type Setting } from '../shell/prefs';
import type { StateStack } from '../shell/stack';
import { FrontSheet, pb } from './sheet';
import { CREDITS, SAMPLE, SETTINGS } from './text';

const BEFORE: readonly Setting[] = ['size', 'font', 'motion', 'sound'];

/** A slider's readout, said aloud with it: its position, or Off at 0. */
const readout = (n: number): string => (n === 0 ? SETTINGS.off : `${n}%`);

export class SettingsSheet extends FrontSheet {
  trace() { return { screen: 'settings' }; }
  private credits = false;
  private prefs: Prefs = currentPrefs();
  /** The switch's turns, one after another, so the save ends at the last one pressed. */
  private turning: Promise<void> = Promise.resolve();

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
    body.append(sample, ...BEFORE.map((setting) => this.row(doc, setting)), ...LEVELS.map((level) => this.slider(doc, level)), this.row(doc, 'introduce'));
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

  /** A range input for one volume level; it moves the sound as it is dragged and does not redraw the sheet under the finger. */
  private slider(doc: Document, level: Level): HTMLElement {
    const input = el(doc, 'input', `set-${level}`);
    input.type = 'range';
    input.min = '0';
    input.max = String(LEVEL_MAX);
    input.step = '1';
    input.value = String(this.prefs[level]);
    input.setAttribute('aria-label', SETTINGS[level]);
    const out = el(doc, 'output', 'level-out', readout(this.prefs[level]));
    input.setAttribute('aria-valuetext', out.textContent ?? '');
    input.addEventListener('input', () => {
      const n = Number(input.value);
      this.prefs = choose(document.documentElement, level, n);
      out.textContent = readout(n);
      input.setAttribute('aria-valuetext', readout(n));
    });
    return el(doc, 'fieldset', 'lane-set', el(doc, 'legend', '', SETTINGS[level]), el(doc, 'div', 'level', input, out));
  }

  private pick(setting: Setting, value: string): void {
    const { save } = this;
    const was = this.prefs.introduce;
    this.prefs = choose(document.documentElement, setting, value as Prefs[typeof setting]);
    this.redraw(`.set-${setting}-${value}`);
    if (setting === 'introduce' && value !== was && save !== null) this.turning = this.turning.then(() => this.turn(save, value === 'on'));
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
