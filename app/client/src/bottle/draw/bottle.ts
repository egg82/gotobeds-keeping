// The bottle on the brewing table and the items beside it. The bottle is a column of layers, top first, each showing its
// item's cut icon (the item id is its icon id, as a charm's is) and what that layer calls now; the empty layers still
// to fill are drawn as dashed slots, the next one marked. The items lie in a tray below, each a button that puts it in
// as the top layer; one already in is dimmed. No bottle sprite fits in the cut set, so the glass is the counter's
// pixel frame, as the mock-up's bottle is a bordered column. An everyday bottle is the tall brown crock instead: the cut
// crock stands where the cork was, and the column is earthenware, not glass.
import { sprite } from '../../counter/art';
import { el } from '../../counter/dom';
import { captionOf } from '../words';
import { control, type Ui } from './control';

function layerRow(doc: Document, ui: Ui, at: number): HTMLElement {
  const { table, hand } = ui;
  const id = hand.plan[at];
  const item = id === undefined ? undefined : table.items.find((x) => x.id === id);
  if (item === undefined) {
    const next = at === hand.plan.length;
    return el(doc, 'li', `bt-layer empty${next ? ' next' : ''}`, el(doc, 'span', 'cap', next ? 'next layer' : ''));
  }
  const laid = at < hand.laid;
  const row = el(doc, 'li', laid ? 'bt-layer laid' : 'bt-layer', sprite(doc, 'icons', item.id, 'item-icon', 'var(--iu)'),
    el(doc, 'span', 'cap', el(doc, 'b', '', item.name), captionOf(table, hand.reading, at)),
    ...(laid ? [el(doc, 'span', 'laid-tag', 'already in')] : []));
  if (laid) row.dataset['laid'] = 'true';
  return row;
}

export function drawBottle(doc: Document, ui: Ui): HTMLElement {
  const rows: HTMLElement[] = [];
  for (let at = ui.hand.layers - 1; at >= 0; at--) rows.push(layerRow(doc, ui, at));
  const body = el(doc, 'ol', 'bt-body', ...rows);
  if (ui.table.everyday) {
    body.setAttribute('aria-label', 'The crock, top layer first');
    return el(doc, 'div', 'bt-bottle crock', sprite(doc, 'props', 'crock', 'bt-crock', 'calc(var(--iu) * 3)'), body);
  }
  body.setAttribute('aria-label', 'The bottle, top layer first');
  return el(doc, 'div', 'bt-bottle', el(doc, 'span', 'bt-cork'), body);
}

function short(ui: Ui, ingredient: string | null): boolean {
  return ingredient !== null && (ui.held[ingredient] ?? 0) === 0;
}

export function drawTray(doc: Document, ui: Ui): HTMLElement {
  const items = ui.table.items.map((item) => {
    const used = ui.hand.plan.includes(item.id);
    const note = short(ui, item.ingredient) ? [el(doc, 'span', 'none', 'none in stock')] : [];
    const button = control(doc, ui, { kind: 'add', item: item.id }, `item-${item.id}`, `pick${used ? ' used' : ''}`,
      sprite(doc, 'icons', item.id, 'item-icon', 'var(--iu)'), el(doc, 'span', '', item.name), ...note);
    button.setAttribute('aria-label', used ? `${item.name}, in the bottle` : `Put in ${item.name}`);
    return button;
  });
  const tray = el(doc, 'div', 'th-charms bt-tray', ...items);
  tray.setAttribute('role', 'group');
  tray.setAttribute('aria-label', 'Add a layer');
  return tray;
}
