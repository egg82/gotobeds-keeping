// The opening before a new save's first morning (issue: what the player keeps and why): the shop's sign in the fog, then
// the account book open on the counter, where the player signs the right-hand page (the save's first command, `name`),
// then the opening's lines in the shop's voice under the book, Ebba's jar label coming with the last. Every step waits
// for a tap; nothing is timed. On a later save of the same account the API says it is skippable, and Skip goes straight
// to signing, or past the lines once signed.
import './opening.css';
import '../book.css';
import type { OpeningView, YouView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el, refuse } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import { play } from '../talk/play';
import { drawSlip } from '../talk/slip';
import type { Talk } from '../talk/talk';
import { drawBook } from './book';
import { OPENING } from './text';

type Step = 'sign' | 'ledger' | 'lines';

export class OpeningState implements PageState {
  trace() { return { screen: 'opening' }; }
  readonly covers = true;
  private layer: HTMLElement | undefined;
  private step: Step = 'sign';
  private index = 0;
  private sending = false;
  private you: YouView;
  private readonly opening: OpeningView;

  /** `named` hands the counter the state the `name` command returned, before the lines are read. */
  constructor(private readonly stack: StateStack, private counter: Counter, private readonly named: (counter: Counter) => void) {
    this.you = counter.you;
    this.opening = counter.opening ?? { ebba: [], lines: [], label: null, skippable: false };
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
    const scene = this.step === 'sign' ? this.signScene(doc) : this.bookScene(doc);
    layer.replaceChildren(el(doc, 'div', `opening at-${this.step}`, fog(doc), scene));
    layer.querySelector<HTMLElement>('.field, .go, .open, .go-in')?.focus({ preventScroll: true });
  }

  private signScene(doc: Document): HTMLElement {
    const board = el(doc, 'div', 'board', el(doc, 'h1', 'board-name', OPENING.sign));
    const goIn = button(doc, 'obj go-in', OPENING.goIn, () => this.to('ledger'));
    return el(doc, 'div', 'opening-stage', board, this.foot(doc, goIn));
  }

  private bookScene(doc: Document): HTMLElement {
    const reading = this.step === 'lines';
    const last = this.index >= this.opening.lines.length - 1;
    const label = reading && last ? this.opening.label : null;
    const sign = reading ? null : (name: string, gender: string, control: HTMLElement) => this.sign(name, gender, control);
    const parts: HTMLElement[] = [drawBook(doc, this.opening.ebba, label, this.you, sign)];
    if (reading) parts.push(this.slip(doc, last));
    return el(doc, 'div', 'opening-stage', ...parts, this.foot(doc, null));
  }

  private slip(doc: Document, last: boolean): HTMLElement {
    const talk: Talk = { items: this.opening.lines.map((line) => ({ line, people: [] })) };
    const slip = drawSlip(doc, talk, this.index, () => { this.index += 1; this.draw(); }, null);
    if (last) slip.querySelector('.foot')?.append(button(doc, 'obj open', OPENING.open, () => this.finish()));
    return slip;
  }

  /** Skip, when the API allows it and there is something left to skip; `main` is the step's own control. */
  private foot(doc: Document, main: HTMLElement | null): HTMLElement {
    const foot = el(doc, 'div', 'opening-foot');
    if (this.opening.skippable && this.step !== 'ledger') {
      foot.append(button(doc, 'obj skip', OPENING.skip, () => (this.step === 'sign' ? this.to('ledger') : this.finish())));
    }
    if (main !== null) foot.append(main);
    return foot;
  }

  private to(step: Step): void {
    this.step = step;
    this.index = 0;
    this.draw();
  }

  private sign(name: string, gender: string, control: HTMLElement): void {
    if (this.sending) return;
    this.sending = true;
    void play(this.counter, 'name', { name, gender }).then((step) => {
      this.sending = false;
      if (step.kind !== 'moved') return refuse(control);
      this.counter = step.counter;
      this.you = step.counter.you;
      this.named(step.counter);
      if (this.opening.lines.length === 0) return this.finish();
      this.to('lines');
    });
  }

  private finish(): void {
    this.stack.pop();
  }
}

function button(doc: Document, className: string, label: string, onTap: () => void): HTMLButtonElement {
  const b = el(doc, 'button', className, label);
  b.type = 'button';
  b.addEventListener('click', onTap);
  return b;
}

/** Fog drifting across the scene in two bands, from the cut set's fog strips. */
function fog(doc: Document): HTMLElement {
  const box = el(doc, 'div', 'opening-fog', el(doc, 'span', 'band far'), el(doc, 'span', 'band near'));
  box.setAttribute('aria-hidden', 'true');
  return box;
}
