// The player's name, asked once at the start of a new save, over the counter. A name and a way to be spoken of, then
// Begin; the rules for a name are the API's, which sends how long one may be and which genders it accepts.
import './name.css';
import type { PageState, StateStack } from '../../shell/stack';
import { el, refuse } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { NAME } from './text';

export class NameSheet implements PageState {
  readonly covers = false;
  private gender: string;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send) {
    this.gender = counter.you.genders.at(-1) ?? '';
  }

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const { genders, name_max: max } = this.counter.you;
    const input = el(doc, 'input', 'field');
    input.maxLength = max;
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.setAttribute('aria-label', NAME.label);
    const choices = genders.map((g) => {
      const b = el(doc, 'button', 'obj', NAME.genders[g] ?? g);
      b.type = 'button';
      b.addEventListener('click', () => {
        this.gender = g;
        for (const other of choices) other.setAttribute('aria-pressed', String(other === b));
      });
      b.setAttribute('aria-pressed', String(g === this.gender));
      return b;
    });
    const group = el(doc, 'fieldset', 'pronouns', el(doc, 'legend', '', NAME.pronouns), el(doc, 'div', 'choices', ...choices));
    const begin = el(doc, 'button', 'obj begin', NAME.begin);
    begin.type = 'submit';
    const form = el(doc, 'form', 'sheet name-sheet', el(doc, 'h2', 'name-head', NAME.heading), input, group, begin);
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const name = input.value.trim();
      if (name === '') return refuse(begin);
      this.send('name', { name, gender: this.gender }, begin);
    });
    layer.append(form);
    input.focus();
  }

  exit(): void {}
}
