// Letting a commission go now, asked first: what it costs and what goes back with it, from the API's `let_go`, then the one
// button that does it. "Keep it" is first in reach and takes the focus, so a stray Enter keeps the commission. The page
// states what the API says and works nothing out.
import type { LetGoView, Screen } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el } from '../dom';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { actionButton, sheetOf } from '../../actions/vocabulary';

/** Whose commission it is and what the API says letting it go does. */
export interface LetGoAsk {
  visit: string;
  /** The patron's first name. */
  first: string;
  view: LetGoView;
}

const lowerThe = (name: string): string => name.replace(/^The /, 'the ');

/** The sheet's title, naming what is let go. */
export function letItGoTitle(ask: LetGoAsk): string {
  if (ask.view.ordinary_customer) return `Let ${ask.first} go without it?`;
  return ask.view.promise_broken || ask.view.ring === null ? `Let ${ask.first}'s commission go?` : `Let ${lowerThe(ask.view.ring)} go?`;
}

/** What it costs and what goes back with it, one sentence a line. */
export function letItGoLines(ask: LetGoAsk): string[] {
  const { first, view } = ask;
  const lines: string[] = [];
  if (view.ordinary_customer) lines.push(`${first} will have to do without it. That's the only cost.`);
  else if (view.promise_broken) lines.push(`You promised ${first} this work${view.promise === null ? '' : `: ${view.promise.phrase}`}. Letting it go breaks that promise, the same as missing its day, and ${first} will trust you less.`);
  else lines.push(`${first}'s commission has already lapsed, so this costs nothing more.`);
  if (view.ring !== null) lines.push(`${view.ring} goes back to ${first}, and you can't call it back later.`);
  if (view.no_second_chance !== null) lines.push(`${view.no_second_chance.called} won't offer to show you the calling again.`);
  return lines;
}

export class LetItGoSheet implements PageState {
  trace() { return { screen: 'let_it_go' }; }
  keep(): Screen { return { screen: 'let_it_go', visit: this.ask.visit }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly ask: LetGoAsk, private readonly send: Send,
    private readonly commands: number) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const keep = actionButton(doc, 'keep_it', {}, 'obj', () => this.stack.pop());
    const go = actionButton(doc, 'let_it_go_sheet', {}, 'obj end-go', (b) => this.send('let_it_go', { visit: this.ask.visit }, b, this.commands));
    const said = el(doc, 'div', 'let-go-said', ...letItGoLines(this.ask).map((line) => el(doc, 'p', 'wait-none', line)));
    const sheet = sheetOf(el(doc, 'div', 'sheet end-sheet', el(doc, 'b', 'sheet-title', letItGoTitle(this.ask)), said, el(doc, 'div', 'wait-foot', keep, go)));
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-label', letItGoTitle(this.ask));
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape' && this.stack.top() === this) this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    keep.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
