// Whether the counter's scrolling layer has more below what is showing (a phone, when a price's card grows the room past
// the screen), as `data-more` on the layer: set while any is hidden, gone at the end of the scroll. The fade that tells
// the player so is drawn from it (talk.css); a scroll-shadow background cannot, since the room paints over it.
function mark(layer: HTMLElement): void {
  if (layer.scrollHeight - layer.scrollTop - layer.clientHeight > 1) layer.dataset['more'] = '';
  else delete layer.dataset['more'];
}

/** Keeps `data-more` true to the layer as it scrolls, is resized, or its room is drawn again or changes height. */
export function trackMore(layer: HTMLElement): void {
  const sizes = new ResizeObserver(() => mark(layer));
  const watch = (): void => { sizes.disconnect(); sizes.observe(layer); if (layer.firstElementChild !== null) sizes.observe(layer.firstElementChild); };
  new MutationObserver(watch).observe(layer, { childList: true });
  layer.addEventListener('scroll', () => mark(layer));
  watch();
}
