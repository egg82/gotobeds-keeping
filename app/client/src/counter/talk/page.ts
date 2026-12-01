// A villager's page in the account book, opened in the talk slot the first time they come to the counter in a save:
// what they trade, the shopkeeper's entries, and Ebba's labels for them in her hand. It closes when the player goes on to
// the visit; whether it is shown at all is the API's (`CounterView.pages`).
import '../book.css';
import type { PageView } from '../../api';
import { el } from '../dom';

const CLOSE = 'Close the book';

export function drawPage(doc: Document, page: PageView, onClose: () => void): HTMLElement {
  const leaf = el(doc, 'div', 'slip book-leaf');
  leaf.dataset['page'] = page.villager.id;
  leaf.setAttribute('aria-label', `Account book: ${page.villager.name}`);
  leaf.append(el(doc, 'h3', 'leaf-name', page.villager.name), el(doc, 'p', 'trades', page.trades));
  leaf.append(...page.history.map((entry) => el(doc, 'p', 'entry', entry)));
  leaf.append(...page.ebba.map((label) => el(doc, 'p', 'jar-label ebba', label)));
  const close = el(doc, 'button', 'obj go', CLOSE);
  close.type = 'button';
  close.addEventListener('click', onClose);
  leaf.append(el(doc, 'div', 'foot', close));
  return leaf;
}
