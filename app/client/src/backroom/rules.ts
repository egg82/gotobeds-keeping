// A working's "Rules" box opens below the fold on a short phone: opening it brings the list into view.
export function revealOnOpen(details: HTMLDetailsElement): HTMLDetailsElement {
  details.firstElementChild?.addEventListener('click', () => {
    if (details.open) return;
    details.addEventListener('toggle', () => details.scrollIntoView({ block: 'nearest' }), { once: true });
  });
  return details;
}
