// Another device, on the lantern post's tag: this shop's code for the other browser to enter, and a code from another
// shop entered here. The code is made when the tag opens for a browser that has an account; what a join would move is
// shown before it commits.
import type { SaveList } from '../api';
import type { StateStack } from '../shell/stack';
import { hasAccount, join, makeCode, preview, saves, type Why } from './calls';
import { codeTag, type CodeFace } from './device-code';
import { enterPart, type JoinFace } from './device-join';
import { failLine, lookFor } from './model';
import { FrontSheet } from './sheet';
import { DEVICE } from './text';

export class DeviceSheet extends FrontSheet {
  trace() { return { screen: 'device' }; }
  private face: CodeFace | null = null;
  private codeLine: string | null = null;
  private mine: SaveList | null = null;
  private joinFace: JoinFace = { typed: '', code: '', look: null, line: null };
  private expiry: number | undefined;

  /** `account` is what the lane last read; `joined` draws the lane afresh from the account a join leaves. */
  constructor(stack: StateStack, private account: boolean, private readonly arrived: string | null, closed: () => void,
    private readonly joined: () => void) {
    super(stack, closed);
    this.joinFace.typed = arrived ?? '';
  }

  protected title(): string {
    return this.account ? DEVICE.heading : DEVICE.enterHeading;
  }

  protected fill(doc: Document, body: HTMLElement): void {
    if (this.account) body.append(codeTag(doc, this.face, this.codeLine, window.location.origin, { again: () => void this.newCode() }));
    const hands = { typed: (c: string) => this.typed(c), check: (c: string) => void this.check(c), join: () => void this.commit(), cancel: () => this.cancelLook() };
    body.append(enterPart(doc, this.joinFace, this.account, hands));
  }

  protected start(): void {
    void this.open();
  }

  protected leave(): void {
    window.clearTimeout(this.expiry);
  }

  private async open(): Promise<void> {
    const [me, mine] = await Promise.all([hasAccount(), saves()]);
    if (this.gone) return;
    this.mine = mine.ok ? mine.value : null;
    this.account = me.ok && me.value;
    if (this.account) await this.newCode();
    else this.redraw(this.arrived === null ? '.codein' : undefined);
    if (this.arrived !== null) void this.check(this.arrived);
  }

  private async newCode(): Promise<void> {
    window.clearTimeout(this.expiry);
    const made = await makeCode();
    if (this.gone) return;
    if (!made.ok) {
      this.face = null;
      this.codeLine = failLine(made.why);
    } else {
      this.face = { code: made.value.code, endsAt: Date.now() + made.value.expires_in_s * 1000 };
      this.codeLine = null;
      this.expiry = window.setTimeout(() => this.ranOut(), made.value.expires_in_s * 1000);
    }
    this.redraw();
  }

  /** One timer at the moment the code stops working, so the tag never shows a code that is dead. */
  private ranOut(): void {
    this.face = null;
    this.codeLine = DEVICE.ranOut;
    this.redraw();
  }

  private async check(code: string): Promise<void> {
    this.joinFace = { typed: code, code, look: null, line: null };
    const found = await preview(code);
    if (this.gone || this.joinFace.typed.trim() !== code) return;
    this.joinFace = { typed: code, code, look: lookFor(found, this.mine, DEVICE.mine, DEVICE.badCode), line: null };
    this.redraw('.look');
  }

  /** A preview stands for the code it looked up: editing the field takes it away. */
  private typed(value: string): void {
    this.joinFace.typed = value;
    if (this.joinFace.look === null || value.trim() === this.joinFace.code) return;
    this.joinFace.look = null;
    this.redraw();
  }

  private async commit(): Promise<void> {
    const done = await join(this.joinFace.code);
    if (this.gone) return;
    if (done.ok) {
      this.stack.remove(this);
      this.joined();
      return;
    }
    this.joinFace = { ...this.joinFace, look: null, line: this.joinFailure(done.why) };
    this.redraw('.look');
  }

  private joinFailure(why: Why): string {
    return why === 'bad-code' ? DEVICE.badCode : failLine(why);
  }

  private cancelLook(): void {
    this.joinFace = { typed: '', code: '', look: null, line: null };
    this.redraw('.codein');
  }
}
