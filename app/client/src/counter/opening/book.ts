// The account book open on the counter: Ebba's last entries in her hand on the left page, the player's page on the right.
// Before the player has signed, the right page is the form that signs it (the save's `name` command); after, their name
// in their own hand. Once the opening reaches its news, the dated lines after her last entry show with nothing written
// beside them, and her jar label.
import type { YouView } from '../../api';
import { el, refuse } from '../dom';
import type { Draft } from './draft';
import type { Step } from '../talk/play';
import { nameLine, OPENING } from './text';

/** `say` puts the line a refused name gets under the field; the line goes at the next edit. */
export type Sign = (name: string, gender: string, control: HTMLElement, say: (line: string) => void) => void;

/** The line a refused name gets from what the server sent with its `bad_name`, or null when it sent none. */
export function nameRefusal(step: Step): string | null {
  return step.kind === 'held' && step.refusal?.code === 'bad_name' ? nameLine(step.refusal.allows) : null;
}

function signForm(doc: Document, you: YouView, sign: Sign, draft: Draft): HTMLElement {
  let gender = you.genders.at(-1) ?? '';
  const input = el(doc, 'input', 'field');
  input.value = draft.read().slice(0, you.name_max);
  let note: HTMLElement | null = null;
  const clear = (): void => { note?.remove(); note = null; go.classList.remove('refused'); };
  input.addEventListener('input', () => { draft.write(input.value); clear(); });
  input.maxLength = you.name_max;
  input.autocomplete = 'off';
  input.spellcheck = false;
  input.setAttribute('aria-label', OPENING.name);
  input.placeholder = OPENING.name;
  const choices = you.genders.map((g) => {
    const b = el(doc, 'button', 'obj', OPENING.genders[g] ?? g);
    b.type = 'button';
    b.setAttribute('aria-pressed', String(g === gender));
    b.addEventListener('click', () => {
      gender = g;
      for (const other of choices) other.setAttribute('aria-pressed', String(other === b));
    });
    return b;
  });
  const group = el(doc, 'fieldset', 'pronouns', el(doc, 'legend', '', OPENING.pronouns), el(doc, 'div', 'choices', ...choices));
  const go = el(doc, 'button', 'obj sign', OPENING.signName);
  go.type = 'submit';
  const form = el(doc, 'form', 'sign-form', input, group, go);
  const say = (line: string): void => {
    clear();
    note = el(doc, 'p', 'name-refused', line);
    note.setAttribute('role', 'alert');
    input.after(note);
  };
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const name = input.value.trim();
    if (name === '') return refuse(go);
    sign(name, gender, go, say);
  });
  return form;
}

function written(doc: Document, className: string, words: string, n: number, writing: boolean): HTMLElement {
  const p = el(doc, 'p', writing ? `${className} writing` : className, words);
  p.style.setProperty('--n', String(n));
  return p;
}

/** What Ebba's page shows once the opening reaches its news. */
export interface News {
  unwritten: string[];
  label: string;
}

/** `news` is null until it should show; `sign` is null once the page is signed, when `you.name` is written there;
 * `draft` keeps a name typed and not yet signed.
 * `fresh` marks what this step brings onto the page, so it is written in once: Ebba's entries when the lines begin, the
 * news when it first shows. */
export function drawBook(doc: Document, ebba: string[], news: News | null, you: YouView, sign: Sign | null, fresh: 'entries' | 'news' | null,
  draft: Draft): HTMLElement {
  const left = el(doc, 'div', 'book-page', ...ebba.map((entry, n) => written(doc, 'ebba', entry, n, fresh === 'entries')));
  if (news !== null) {
    left.append(...news.unwritten.map((date, n) => written(doc, 'ebba bare', date, n, fresh === 'news')));
    left.append(written(doc, 'jar-label ebba', news.label, news.unwritten.length, fresh === 'news'));
  }
  const right = el(doc, 'div', 'book-page own');
  right.append(sign === null ? el(doc, 'p', 'signed', you.name ?? '') : signForm(doc, you, sign, draft));
  const book = el(doc, 'div', 'book', left, right);
  book.setAttribute('aria-label', 'Account book');
  return book;
}
