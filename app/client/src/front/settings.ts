// Settings, from the corner plate: text size, font, motion and sound, each applied the moment it is pressed and shown on a
// counter line at the top. Kept by this browser (shell/prefs.ts). Credits is a page inside the sheet.
import { el } from '../counter/dom';
import { CHOICES, choose, currentPrefs, type Prefs, type Setting } from '../shell/prefs';
import type { StateStack } from '../shell/stack';
import { FrontSheet, pb } from './sheet';
import { CREDITS, SAMPLE, SETTINGS } from './text';

const ROWS: readonly Setting[] = ['size', 'font', 'motion', 'sound', 'volume'];

export class SettingsSheet extends FrontSheet {
  trace() { return { screen: 'settings' }; }
  private credits = false;
  private prefs: Prefs = currentPrefs();

  constructor(stack: StateStack, closed: () => void) {
    super(stack, closed);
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
    this.prefs = choose(document.documentElement, setting, value as Prefs[typeof setting]);
    this.redraw(`.set-${setting}-${value}`);
  }

  private openCredits(): void {
    this.credits = true;
    this.redraw();
  }
}
