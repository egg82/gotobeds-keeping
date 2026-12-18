// Whether a scrolling box of the counter has more below what is showing, as `data-more` on it: set while any is hidden,
// gone at the end of the scroll. The fade that tells the player so is drawn from it: on a phone the layer's, when a price's
// card grows the room past the screen (talk.css), and on a desk the stock's (make.css); a scroll-shadow background cannot,
// since the room paints over it.
function mark(box: HTMLElement): void {
  if (box.scrollHeight - box.scrollTop - box.clientHeight > 1) box.dataset['more'] = '';
  else delete box.dataset['more'];
}

/** Keeps `data-more` true to the layer and its stock as each scrolls, is resized, or the room is drawn again or changes
 * height. A room drawn again keeps the stock where the player had scrolled it, and the stock takes the keyboard's focus
 * while it scrolls, as nothing in it does. */
export function trackMore(layer: HTMLElement): void {
  let stock: HTMLElement | null = null;
  let top = 0;
  const fit = (): void => {
    mark(layer);
    if (stock === null) return;
    delete stock.dataset['scrolls']; // measured in all the space there is: the candle takes some back once it scrolls
    if (stock.scrollHeight - stock.clientHeight > 1) {
      stock.dataset['scrolls'] = '';
      stock.tabIndex = 0;
    } else stock.removeAttribute('tabindex');
    stock.scrollTop = top;
    mark(stock);
  };
  const sizes = new ResizeObserver(fit);
  const watch = (): void => {
    sizes.disconnect();
    stock = layer.querySelector<HTMLElement>('.stock');
    for (const box of [layer, layer.firstElementChild, stock, ...(stock?.children ?? [])]) if (box !== null) sizes.observe(box);
  };
  new MutationObserver(watch).observe(layer, { childList: true });
  layer.addEventListener('scroll', () => mark(layer));
  layer.addEventListener('scroll', (e) => {
    if (stock === null || e.target !== stock) return;
    top = stock.scrollTop;
    mark(stock);
  }, true);
  watch();
}
