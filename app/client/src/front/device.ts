// Another device: this shop's code for the other browser to enter, and a code from another shop entered here. The code
// is made when the door opens for a browser that has an account; what a join would move is shown before it commits.
import type { SaveList } from '../api';
import { el } from '../counter/dom';
import type { StateStack } from '../shell/stack';
import { hasAccount, join, makeCode, preview, saves, type Why } from './calls';
import { codeTag, type CodeFace } from './device-code';
import { enterPart, type JoinFace } from './device-join';
import { failLine, lookFor } from './model';
import { scene, sign } from './scene';
import { Screen, button } from './stage';
import { DEVICE } from './text';

export interface DeviceHands {
  /** The door closed with nothing joined: the title reads the shelf again. */
  left(): void;
  /** A join went through: the title is drawn afresh from the account the browser now has. */
  joined(): void;
}

export class DeviceScreen extends Screen {
  private doc: Document | undefined;
  private account = false;
  private face: CodeFace | null = null;
  private codeLine: string | null = null;
  private mine: SaveList | null = null;
  private join: JoinFace = { typed: '', look: null, line: null };
  private expiry: number | undefined;

  constructor(private readonly stack: StateStack, private readonly arrived: string | null, private readonly hands: DeviceHands) {
    super();
  }

  protected start(doc: Document): void {
    this.doc = doc;
    this.join.typed = this.arrived ?? '';
    this.draw();
    void this.open();
  }

  protected back(): void {
    this.stack.pop();
  }

  protected leave(): void {
    window.clearTimeout(this.expiry);
    this.hands.left();
  }

  private async open(): Promise<void> {
    const [me, mine] = await Promise.all([hasAccount(), saves()]);
    this.mine = mine.ok ? mine.value : null;
    this.account = me.ok && me.value;
    if (this.account) await this.newCode();
    this.draw();
    if (!this.account && this.arrived === null) this.layer?.querySelector<HTMLInputElement>('.code-field')?.focus();
    if (this.arrived !== null) void this.check(this.arrived);
  }

  private async newCode(): Promise<void> {
    window.clearTimeout(this.expiry);
    const made = await makeCode();
    if (!made.ok) {
      this.face = null;
      this.codeLine = failLine(made.why);
    } else {
      this.face = { code: made.value.code, endsAt: Date.now() + made.value.expires_in_s * 1000 };
      this.codeLine = null;
      this.expiry = window.setTimeout(() => this.ranOut(), made.value.expires_in_s * 1000);
    }
    this.draw();
  }

  /** One timer at the moment the code stops working, so the tag never shows a code that is dead. */
  private ranOut(): void {
    this.face = null;
    this.codeLine = DEVICE.ranOut;
    this.draw();
  }

  private async check(code: string): Promise<void> {
    this.join = { typed: code, look: null, line: null };
    const found = await preview(code);
    this.join = { typed: code, look: lookFor(found, this.mine, DEVICE.mine, DEVICE.badCode), line: null };
    this.draw();
  }

  private async commit(): Promise<void> {
    const joined = await join(this.join.typed);
    if (joined.ok) return this.hands.joined();
    this.join = { ...this.join, look: null, line: this.joinFailure(joined.why) };
    this.draw();
  }

  private joinFailure(why: Why): string {
    return why === 'bad-code' ? DEVICE.badCode : failLine(why);
  }

  private draw(): void {
    const doc = this.doc;
    if (doc === undefined) return;
    const typing = this.layer?.querySelector<HTMLInputElement>('.code-field');
    if (typing !== null && typing !== undefined) this.join.typed = typing.value;
    const focused = typing !== null && typing !== undefined && doc.activeElement === typing;
    const center = el(doc, 'div', 'device-center', sign(doc, DEVICE.heading, true));
    if (this.account) center.append(codeTag(doc, this.face, this.codeLine, window.location.origin, { again: () => void this.newCode() }));
    const hands = { check: (c: string) => void this.check(c), join: () => void this.commit(), cancel: () => this.cancelLook() };
    center.append(enterPart(doc, this.join, hands));
    center.append(el(doc, 'div', 'menu', button(doc, 'back', () => this.stack.pop(), 'Back')));
    this.show(scene(doc, center, 'slim'));
    if (focused) this.layer?.querySelector<HTMLInputElement>('.code-field')?.focus();
  }

  private cancelLook(): void {
    this.join = { typed: '', look: null, line: null };
    this.draw();
  }
}
