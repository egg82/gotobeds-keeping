// Just enough of the DOM to draw a working's page state and tap it: elements that nest, carry classes, data keys and
// click listeners, a selector for the few shapes the states query, and a document that holds focus and key listeners.
// Node has no DOM, and the drawing code only builds elements and wires clicks.
type Listener = (e: { key?: string }) => void;
type Kid = FakeElement | string;

export class FakeDocument {
  focused: FakeElement | null = null;
  readonly documentElement = new FakeElement('html', this);
  readonly body = new FakeElement('body', this);
  get activeElement(): FakeElement | null { return this.focused; }
  readonly listeners: Record<string, Listener[]> = {};
  createElement(tag: string): FakeElement { return new FakeElement(tag, this); }
  createTextNode(text: string): string { return text; }
  createElementNS(_ns: string, tag: string): FakeElement { return new FakeElement(tag, this); }
  addEventListener(type: string, fn: Listener): void { (this.listeners[type] ??= []).push(fn); }
  removeEventListener(type: string, fn: Listener): void {
    this.listeners[type] = (this.listeners[type] ?? []).filter((l) => l !== fn);
  }
  press(key: string): void { for (const l of this.listeners['keydown'] ?? []) l({ key }); }
  dispatchEvent(e: Event): boolean { for (const l of this.listeners[e.type] ?? []) l(e as { key?: string }); return true; }
}

export class FakeElement {
  className = '';
  type = '';
  open = false;
  disabled = false;
  readonly dataset: Record<string, string> = {};
  readonly attrs: Record<string, string> = {};
  readonly style = { props: {} as Record<string, string>, setProperty(k: string, v: string) { this.props[k] = v; } };
  readonly kids: Kid[] = [];
  readonly clickers: Listener[] = [];
  readonly changers: Listener[] = [];
  readonly submitters: Listener[] = [];
  readonly inputters: Listener[] = [];
  parent: FakeElement | null = null;
  clientWidth = 1000;
  clientHeight = 700;
  offsetWidth = 0;
  readonly classList = {
    add: (...cs: string[]) => { for (const c of cs) if (!this.classes().includes(c)) this.className = `${this.className} ${c}`.trim(); },
    remove: (c: string) => { this.className = this.classes().filter((x) => x !== c).join(' '); },
    contains: (c: string) => this.classes().includes(c),
    toggle: (c: string, on: boolean) => { if (on) this.classList.add(c); else this.classList.remove(c); },
  };

  constructor(readonly tag: string, readonly ownerDocument: FakeDocument) {}

  private classes(): string[] { return this.className.split(' ').filter((c) => c !== ''); }
  setAttribute(k: string, v: string): void { this.attrs[k] = v; }
  addEventListener(type: string, fn: Listener): void {
    if (type === 'click') this.clickers.push(fn);
    if (type === 'change') this.changers.push(fn);
    if (type === 'submit') this.submitters.push(fn);
    if (type === 'input') this.inputters.push(fn);
  }
  append(...kids: Kid[]): void {
    for (const k of kids) {
      if (typeof k !== 'string') k.parent = this;
      this.kids.push(k);
    }
  }
  replaceChildren(...kids: Kid[]): void { this.kids.length = 0; this.append(...kids); }
  prepend(...kids: Kid[]): void { const rest = this.kids.splice(0); this.append(...kids, ...rest); }
  insertBefore(kid: FakeElement, before: FakeElement | null): void {
    kid.parent = this;
    this.kids.splice(before === null ? this.kids.length : this.kids.indexOf(before), 0, kid);
  }
  after(kid: FakeElement): void {
    const { parent } = this;
    if (parent === null) return;
    kid.parent = parent;
    parent.kids.splice(parent.kids.indexOf(this) + 1, 0, kid);
  }
  replaceWith(other: FakeElement): void {
    const { parent } = this;
    if (parent === null) return;
    parent.kids[parent.kids.indexOf(this)] = other;
    [other.parent, this.parent] = [parent, null];
  }
  contains(other: FakeElement | null): boolean { return other !== null && (other === this || this.all().includes(other)); }
  get lastElementChild(): FakeElement | null { return this.kids.filter((k): k is FakeElement => typeof k !== 'string').at(-1) ?? null; }
  get parentElement(): FakeElement | null { return this.parent; }
  get tagName(): string { return this.tag.toUpperCase(); }
  get previousElementSibling(): FakeElement | null {
    const before = this.parent?.kids.slice(0, this.parent.kids.indexOf(this)) ?? [];
    return before.filter((k): k is FakeElement => typeof k !== 'string').at(-1) ?? null;
  }
  get isConnected(): boolean { return this.parent !== null; }
  remove(): void { this.parent?.kids.splice(this.parent.kids.indexOf(this), 1); this.parent = null; }
  focus(): void { this.ownerDocument.focused = this; }
  input(value: string): void { this.value = value; for (const i of this.inputters) i({}); }
  value = '';
  selectionStart: number | null = null;
  setSelectionRange(start: number): void { this.selectionStart = start; }
  change(): void { for (const c of this.changers) c({}); }
  click(): void { for (const c of this.clickers) c({}); }
  submit(): void { for (const c of this.submitters) c({ preventDefault: () => undefined } as { key?: string }); }
  get text(): string { return this.kids.map((k) => (typeof k === 'string' ? k : k.text)).join(''); }

  /** One simple selector, or several with commas, each of them one or more parts an ancestor apart. */
  private matches(sel: string): boolean {
    if (sel.includes(', ')) return sel.split(', ').some((one) => this.matches(one));
    const gap = sel.startsWith('[') ? -1 : sel.lastIndexOf(' ');
    if (gap !== -1) return this.matches(sel.slice(gap + 1)) && this.parent?.closest(sel.slice(0, gap)) != null;
    const data = /^\[data-([a-z]+)="(.*)"\]$/.exec(sel);
    if (data !== null) return this.dataset[data[1] ?? ''] === data[2];
    const unless = /^(.*):not\(\[([a-z-]+)\]\)$/.exec(sel);
    if (unless !== null) return this.matches(unless[1] ?? '') && this.attrs[unless[2] ?? ''] === undefined;
    const [tag = '', ...classes] = sel.split('.');
    return (tag === '' || tag === this.tag) && classes.every((c) => this.classes().includes(c));
  }
  all(): FakeElement[] {
    return this.kids.flatMap((k) => (typeof k === 'string' ? [] : [k, ...k.all()]));
  }
  querySelectorAll<T = HTMLElement>(sel: string): T[] {
    return this.all().filter((e) => e.matches(sel)) as unknown as T[]; // fake nodes as the page's type -- node has no DOM
  }
  closest<T = HTMLElement>(sel: string): T | null {
    return (this.matches(sel) ? this : this.parent?.closest<T>(sel) ?? null) as T | null;
  }
  querySelector<T = HTMLElement>(sel: string): T | null {
    return (this.all().find((e) => e.matches(sel)) ?? null) as T | null;
  }
}

/** The element as the page's own type, for handing to code written against the real DOM. */
export const asDom = (e: FakeElement): HTMLElement => e as unknown as HTMLElement; // a fake DOM node -- node has no DOM

/** The fake document as the page's own type. */
export const asDoc = (d: FakeDocument): Document => d as unknown as Document; // a fake document -- node has no DOM
/** What the page drew, as the fake it is. */
export const asFake = (e: HTMLElement): FakeElement => e as unknown as FakeElement; // drawn over the fake document -- node has no DOM

/** The fake as a test sees it: tap by selector. */
export function tap(layer: FakeElement, sel: string): FakeElement {
  const hit = layer.querySelector<FakeElement>(sel);
  if (hit === null) throw new Error(`nothing matches ${sel}`);
  hit.click();
  return hit;
}

/** A guided First's closing screen: the one line, then the one control back, and nothing else live on the page. */
export function closingOf(layer: FakeElement): { line: string; shape: string[]; live: string[] } {
  const box = layer.querySelector<FakeElement>('.th-guide.done');
  if (box === null) throw new Error('no closing line');
  return {
    line: box.querySelector<FakeElement>('.now')?.text ?? '', shape: box.all().map((e) => e.tag),
    live: layer.all().filter((e) => e.tag === 'button' && e.attrs['aria-disabled'] === undefined).map((e) => e.text),
  };
}

/** Lets a tapped control's awaited command settle. */
export const settle = (): Promise<void> => new Promise((done) => setTimeout(done, 0));

type Reply = { status: number; body?: unknown };

/** Stands in for the server on `fetch`: answers each command in turn and keeps what was posted. */
export function serve(...replies: Reply[]): { posted: { url: string; body: unknown }[]; restore(): void } {
  const posted: { url: string; body: unknown }[] = [];
  const real = globalThis.fetch;
  globalThis.fetch = (async (url: string, init: RequestInit) => {
    posted.push({ url, body: JSON.parse(String(init.body)) });
    const reply = replies.shift() ?? { status: 500 };
    return { ok: reply.status === 200, status: reply.status, json: async () => reply.body ?? {} };
  }) as unknown as typeof fetch; // the stand-in answers only what postCommand reads -- not a whole Response
  return { posted, restore: () => { globalThis.fetch = real; } };
}

/** A resize observer that never fires: the layer's size is whatever the fake says. */
export function stubObserver(): void {
  (globalThis as { ResizeObserver?: unknown }).ResizeObserver = class { observe(): void {} disconnect(): void {} };
}

/** A server that answers nothing until told: each request on `fetch` waits, in order, for `answer`. */
export function holdFetch(): { asked: string[]; answer(status: number, body?: unknown): Promise<void>; restore(): void } {
  const asked: string[] = [];
  const waiting: ((reply: unknown) => void)[] = [];
  const real = globalThis.fetch;
  globalThis.fetch = ((url: string) => {
    asked.push(url);
    return new Promise((done) => waiting.push(done));
  }) as unknown as typeof fetch; // the stand-in answers only what the api reads -- not a whole Response
  return {
    asked,
    answer: async (status, body = {}) => {
      const next = waiting.shift();
      if (next === undefined) throw new Error('nothing is waiting for an answer');
      next({ ok: status < 300, status, json: async () => structuredClone(body) });
      await settle();
    },
    restore: () => { globalThis.fetch = real; },
  };
}
