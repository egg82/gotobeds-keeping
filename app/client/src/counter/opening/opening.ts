// The opening before a new save's first morning (issue: what the player keeps and why): the account book open on the
// counter, where the player signs the right-hand page (the save's first command, `name`), then the opening's lines in the
// shop's voice, each over the picture its `backdrop` names and each added to a page that keeps the lines before it.
// Every step waits for a tap; nothing is timed. On a later save of the same account the API says it is skippable, and
// Skip goes straight past the lines once signed. The counter underneath stays empty until the opening ends: the last
// line's button takes the named state to it and the opening's layer eases away, so the first visitor is there as it clears.
// Once signed, the line being read is kept in the save's place, so a reload opens the lines again where they were.
import './opening.css';
import '../book.css';
import type { LineView, OpeningView, Screen, YouView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el, refuse } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import { play } from '../talk/play';
import { currentPrefs } from '../../shell/prefs';
import { drawBackdrop, fitBackdrop, takeOver } from '../backdrop';
import { drawBook, nameRefusal, type News } from './book';
import { ledgerDraft, type Draft } from './draft';
import { drawPage } from './page';
import { OPENING } from './text';

/** How long the layer takes to clear (opening.css, `.leaving`), after which it is removed. */
const CLEARING_MS = 900;

type Step = 'ledger' | 'lines';

export class OpeningState implements PageState {
  trace() { return { screen: 'opening' }; }
  readonly covers = false;
  clearing = false;
  private layer: HTMLElement | undefined;
  private step: Step = 'ledger';
  private index = 0;
  private sending = false;
  private finished = false;
  private you: YouView;
  private readonly opening: OpeningView;
  private readonly draft: Draft;

  /** `named` hands the counter the state the `name` command returned, before the lines are read. `reading`: the line a
   * reload found being read, for a counter already signed. */
  constructor(private readonly stack: StateStack, private counter: Counter, private readonly named: (counter: Counter) => void,
    reading: number | null = null) {
    this.you = counter.you;
    this.draft = ledgerDraft(counter.saveId);
    this.opening = counter.opening ?? { ebba: [], news_from: 0, unwritten: [], lines: [], label: null, skippable: false };
    if (reading !== null) [this.step, this.index] = ['lines', Math.min(reading, Math.max(this.opening.lines.length - 1, 0))];
  }

  keep(): Screen | null {
    return this.step === 'lines' && !this.finished ? { screen: 'opening', index: this.index } : null;
  }

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('sheet-layer', 'opening-layer');
    this.draw();
  }

  exit(): void {}

  private draw(): void {
    const layer = this.layer;
    if (layer === undefined) return;
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const doc = layer.ownerDocument;
    const backdrop = drawBackdrop(doc, this.counter, this.shownLine(), 'opening-view');
    takeOver(backdrop, layer.querySelector<HTMLElement>('.scene-pane'));
    layer.replaceChildren(...(backdrop === null ? [] : [backdrop]), el(doc, 'div', `opening at-${this.step}`, this.bookScene(doc)));
    fitBackdrop(backdrop);
    layer.querySelector<HTMLElement>('.field, .go, .open')?.focus({ preventScroll: true });
  }

  /** The line being read, whose picture is drawn; none while the ledger is being signed, which shows the counter's own. */
  private shownLine(): LineView | null {
    return this.step === 'lines' ? this.opening.lines[this.index] ?? null : null;
  }

  /** The ledger shows on the counter's pictures; Ebba's news shows from the line the content names. */
  private bookScene(doc: Document): HTMLElement {
    const reading = this.step === 'lines';
    const news: News | null = reading && this.index >= this.opening.news_from
      ? { unwritten: this.opening.unwritten, label: this.opening.label ?? '' } : null;
    const fresh = !reading ? 'entries' : this.index === this.opening.news_from ? 'news' : null;
    const sign = reading ? null : (name: string, gender: string, control: HTMLElement, say: (line: string) => void) => this.sign(name, gender, control, say);
    const parts: HTMLElement[] = [];
    if ((this.shownLine()?.backdrop ?? 'counter') === 'counter') parts.push(drawBook(doc, this.opening.ebba, news, this.you, sign, fresh, this.draft));
    if (reading) parts.push(this.page(doc));
    return el(doc, 'div', 'opening-stage', ...parts, this.foot(doc));
  }

  private page(doc: Document): HTMLElement {
    const last = this.index >= this.opening.lines.length - 1;
    const finish = last ? button(doc, 'obj open', OPENING.open, () => this.finish(true)) : null;
    return drawPage(doc, this.opening.lines, this.index, () => { this.index += 1; this.draw(); this.stack.kept(); }, finish);
  }

  /** Skip, while the lines are being read and the API allows it. */
  private foot(doc: Document): HTMLElement {
    const foot = el(doc, 'div', 'opening-foot');
    if (this.opening.skippable && this.step === 'lines') {
      foot.append(button(doc, 'obj skip', OPENING.skip, () => this.finish(false)));
    }
    return foot;
  }

  private to(step: Step): void {
    this.step = step;
    this.index = 0;
    this.draw();
    this.stack.kept();
  }

  private sign(name: string, gender: string, control: HTMLElement, say: (line: string) => void): void {
    if (this.sending) return;
    this.sending = true;
    void play(this.counter, 'name', { name, gender, introduce: currentPrefs().introduce === 'on' }).then((step) => {
      this.sending = false;
      if (step.kind !== 'moved') {
        const line = step.message ?? nameRefusal(step);
        if (line !== null) say(line);
        return step.message === null ? refuse(control) : undefined;
      }
      this.draft.write('');
      this.counter = step.counter;
      this.you = step.counter.you;
      if (this.opening.lines.length === 0) return this.finish(false);
      this.to('lines');
    });
  }

  /** Hands the counter underneath the named state, then removes the layer: at once, or after it has eased away. */
  private finish(ease: boolean): void {
    if (this.finished) return;
    this.finished = true;
    this.stack.kept();
    const layer = this.layer;
    if (!ease || layer === undefined) {
      this.stack.remove(this);
      return this.named(this.counter);
    }
    this.clearing = true;
    layer.classList.add('leaving');
    this.stack.reach();
    this.named(this.counter); // once the counter is in reach, since it takes the focus
    setTimeout(() => this.stack.remove(this), CLEARING_MS);
  }
}

function button(doc: Document, className: string, label: string, onTap: () => void): HTMLButtonElement {
  const b = el(doc, 'button', className, label);
  b.type = 'button';
  b.addEventListener('click', onTap);
  return b;
}
