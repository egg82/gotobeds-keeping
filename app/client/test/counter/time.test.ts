// Passing time: what ending a slot lets go, which waits the calendar may offer, what each shows before it is committed,
// and what days passing look like once it is. Every body is captured API output (test/counter/fixtures).
import assert from 'node:assert/strict';
import type { CommandResult, EndSlotPreviewView, LineView, StateView, WaitPreviewView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { said, shown } from '../figures';
import { play } from '../../src/counter/talk/play';
import { lapseLines, letGoLines } from '../../src/counter/time/letgo';
import { lapseText, loadDetail, loadOptions, passText, passingText } from '../../src/counter/time/waits';
import bryonyState from './fixtures/bryony_state.json';
import dueToday from './fixtures/state_commission_due_today.json';
import lapsing from './fixtures/lapse/state_commission_lapsing.json';
import endAfternoon from './fixtures/end_slot_preview_afternoon.json';
import endMorning from './fixtures/end_slot_preview_morning.json';
import endNight from './fixtures/end_slot_preview_night_lapse.json';
import endRing from '../backroom/fixtures/end_slot_preview_ring_gives_way.json';
import endStay from './fixtures/stay/end_slot_preview_on.json';
import endStayGone from './fixtures/stay/end_slot_preview_gone.json';
import endWant from './fixtures/want/end_slot_preview.json';
import endSlot from './fixtures/end_slot_result.json';
import previewCarter from './fixtures/wait_preview_carter.json';
import previewLapse from './fixtures/lapse/wait_preview_lapse.json';
import refusedPlayed from './fixtures/wait_refused_played_day.json';
import waitCarter from './fixtures/wait_for_carter_result.json';
import waitLapse from './fixtures/lapse/wait_for_lapse_result.json';
import waitableOne from './fixtures/waitable_day_one.json';
import waitableFortySeven from './fixtures/lapse/waitable_day_forty_seven.json';
import keptEel from '../make/fixtures/made_kept_eel.json';
import slotDone from './fixtures/settled/slot_done.json';
import { endSlot as endTheSlot } from '../../src/counter/time/end';
import type { PageState, StateStack } from '../../src/shell/stack';
import { repliesOf } from '../../src/counter/talk/place';

const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status });
const counterOf = (state: unknown) => counterFrom(state as StateView);

// Ending a slot says what it lets go from the API's preview: each beat ahead by its effect (a commission with its due day),
// the hours left unspent, and at night that the day turns and which commissions lapse.
const morning = endMorning as EndSlotPreviewView;
const inMorning = { ...counterOf(bryonyState).slot, id: 'morning', label: 'Morning' };
const inNight = { ...inMorning, id: 'night', label: 'Night' };
assert.deepEqual(letGoLines(morning, inMorning).map(shown), [
  'Bryony Teale leaves. The case goes to the wall as a commission, due Saturday 14 February.',
  `${morning.ahead[2]?.who[0]?.name ?? ''} leaves unserved.`, // the day's ordinary customer, whoever the capture's seed brought
  "There's more to this morning in the shop. Ending now passes it by.", // the two unseen beats, said once
  '4 h unspent',
]);
assert.equal(morning.ahead[2]?.effect, 'leaves');
assert.deepEqual(lapseLines(morning), [], 'a day that does not turn lapses nothing');
const callingBack = { ...morning.ahead[1]!, who: morning.ahead[0]!.who, takes: [{ id: 'sleep_tea', name: 'Sleep tea' }] };
assert.deepEqual(letGoLines({ ...morning, ahead: [callingBack] }, inMorning)[0], 'Bryony Teale collects the sleep tea and leaves.',
  'a villager calling back takes what was set aside for them as the slot ends');
assert.deepEqual(letGoLines(endAfternoon as EndSlotPreviewView, inMorning).map(shown), ['No one is at the counter.', '4 h unspent'],
  "Ebba's label, a scene with nobody in it, went by in the morning");
const night = endNight as EndSlotPreviewView;
assert.deepEqual(letGoLines(night, inNight).map(shown), ['No one is at the counter.', '6 h unspent', 'The day ends and the next begins.']);
assert.equal(said(letGoLines(night, inNight)[1]!), '6 hours go unspent', 'and says it in words');
assert.deepEqual(letGoLines({ ...night, skip_line: (endRing as EndSlotPreviewView).skip_line }, inNight).map(shown), ['No one is at the counter.', '6 h unspent'],
  'days that pass say so in their own line, which stands where the day-turn line would');
const lapseNames = (p: EndSlotPreviewView) => lapseLines(p).map((l) => l.line);
assert.deepEqual(lapseNames(night), ['Lettice Crane · due Sunday 8 March']);
assert.equal(lapseLines(night)[0]?.under, null, 'a commission the cart did not miss has no line under it');
// A commission the cart missed carries the server's line, drawn whole under the lapse (never shortened).
const span = (text: string) => ({ text, points_at: [], cue: null });
const cartLine = { id: 'cart_missed', speaker: { kind: 'shop', id: null, name: null }, mood: 'neutral', figures: [],
  spans: [span("Josiah's cart had "), span('horse chestnuts'), span(' on Wednesday 30 September.')] } as LineView;
const missedNight = { ...night, lapses: [{ ...night.lapses[0]!, cart_missed: { ingredient: { id: 'horse_chestnuts', name: 'Horse chestnuts', icon: null }, day: night.lapses[0]!.due, line: cartLine } }] };
assert.deepEqual(lapseLines(missedNight as EndSlotPreviewView),
  [{ line: 'Lettice Crane · due Sunday 8 March', under: "Josiah's cart had horse chestnuts on Wednesday 30 September." }]);
// A slack ring's last night says it gives way as the day turns, named and dated as the wall shows it.
assert.deepEqual(lapseNames(endRing as EndSlotPreviewView), ["Kit's keeping · gives way after Friday 2 October"]);
assert.deepEqual(lapseLines(endRing as EndSlotPreviewView).map((l) => l.under), ['If it gives way, Kit starts growing again.'],
  'and says what comes back under it');
assert.deepEqual(lapseLines(endRing as EndSlotPreviewView).map((l) => l.ring), [true], "a ring's line is marked, so the list draws it full size");
// A lapsing commission whose object stays is not listed as lost: the sheet says the stay, and the night it ends lists it.
const stays = endStay as EndSlotPreviewView;
assert.deepEqual(lapseLines(stays), []);
assert.deepEqual(letGoLines(stays, inMorning).map(shown).slice(0, 2),
  ['No one is at the counter.', "Wat Fenner's commission lapses. The mare's browband stays with you until Friday night."]);
assert.deepEqual(lapseNames(endStayGone as EndSlotPreviewView), ["The mare's browband · can't be called back after Friday night"]);
// A want holding the slot is let go for the rest of the day, in the shop's line from the preview.
assert.deepEqual(letGoLines(endWant as EndSlotPreviewView, inMorning).map(shown), ['No one is at the counter.', 'The eels go unsalted today.', '3 h unspent']);
assert.equal((endWant as EndSlotPreviewView).lets_go, true, 'so the sheet asks first');
// The cart afternoon with a lot left unbought: the line saying it goes on, then, for each promise whose last cart this is, the API's
// line saying no other brings what it lacks (`cart_last`), before the wants and the hours.
const cartSay = (text: string) => ({ ...(endWant as EndSlotPreviewView).wants[0]!, spans: [{ text, points_at: [], cue: null }] });
const onCart = { ...(endAfternoon as EndSlotPreviewView), cart: cartSay('The cart goes on without your order.'),
  cart_last: [cartSay("No other cart brings camphor before Ivy's camphor ointment is due.")] };
assert.deepEqual(letGoLines(onCart, inMorning).map(shown), ['The cart goes on without your order.',
  "No other cart brings camphor before Ivy's camphor ointment is due.", '4 h unspent']);
const bryonyAhead = morning.ahead[0];
assert.ok(bryonyAhead !== undefined);
const wilf = { ...bryonyAhead, kind: 'trade' as const, effect: 'leaves' as const, due: null,
  who: [{ id: 'wilf', name: 'Wilf Saberton', called: 'Wilf', portrait: 'wilf' }] };
const plainVisit = { ...morning, ahead: [{ ...wilf, kind: 'diagnosis' as const }], hours_unspent: 1 };
assert.deepEqual(letGoLines(plainVisit, inMorning).map(shown), ['Wilf Saberton leaves unserved.', '1 h unspent']);
assert.equal(letGoLines({ ...morning, ahead: [{ ...wilf, kind: 'scene' as const }] }, inMorning)[0], 'Wilf Saberton leaves.', 'a scene keeps its own line');
assert.equal(said(letGoLines(plainVisit, inMorning)[1]!), '1 hour goes unspent');
assert.deepEqual(letGoLines({ ...morning, ahead: [wilf], hours_unspent: 0 }, inMorning), ['Wilf Saberton leaves without trading.'], 'a waiting trade keeps its own line; no hours left, none said to go unspent');
assert.deepEqual(letGoLines({ ...morning, ahead: [{ ...wilf, effect: 'settles' as const }], hours_unspent: 0 }, inMorning), ['Wilf Saberton leaves, and the trade settles as they go.'], 'a settling trade is made as it goes');

// The calendar offers only the waits the rules allow now (docs/decisions/principles.md, "Every option works as worded,
// and none is offered twice"), and nothing is asked of the api per target.
const asked: string[] = [];
const fetcher: typeof fetch = async (input) => {
  asked.push(String(input));
  return json(waitableOne);
};
const options = await loadOptions(7, fetcher);
assert.deepEqual(asked, ['/api/saves/7/waitable']);
assert.deepEqual(options.map((o) => [o.id, o.label]), [['carter', 'The carter']], 'on day one only the carter can be waited for; refused waits are not offered');
const later = await loadOptions(7, async () => json(waitableFortySeven));
assert.ok(later.length > 0 && later.every((o) => o.arrives.day > 0), 'each offered wait names the day it lands on');
const waitableBodies = JSON.stringify([waitableOne, waitableFortySeven]);
assert.ok(!waitableBodies.includes('"days"') && !waitableBodies.includes('"preview"'), 'the list carries no preview: the days come with the row opened');

// The opened row asks for its own preview, by target, and a preview that cannot be had opens nothing.
const carter = options[0]!;
const askedFor: string[] = [];
const detail = await loadDetail(7, carter, async (input) => { askedFor.push(String(input)); return json(previewCarter); });
assert.deepEqual(askedFor, ['/api/saves/7/wait-preview?target=carter']);
assert.deepEqual(detail?.preview, previewCarter);
assert.equal(await loadDetail(7, carter, async () => json({ error: 'played_day_between' }, 422)), null);
const unreachable: typeof fetch = async () => { throw new TypeError('offline'); };
assert.deepEqual(await loadOptions(7, unreachable), [], 'a list that cannot be had offers nothing');
assert.deepEqual(await loadOptions(7, async () => json({ error: 'save_unavailable' }, 503)), []);

// The preview is drawn as it came: the days that pass by their dates, and what lapses with who and when.
assert.deepEqual(passText(previewCarter as WaitPreviewView), ['Monday 2 February']);
const lapse = previewLapse as WaitPreviewView;
assert.deepEqual(passText(lapse), ['Friday 20 March', 'Saturday 21 March', 'Sunday 22 March', 'Monday 23 March']);
assert.deepEqual(lapseText(lapse, (lapsing as StateView).ledger), [{ line: 'Bryony Teale · due Monday 23 March', under: null }]);
assert.deepEqual(lapseText(previewCarter as WaitPreviewView, []), [], 'nothing falls due, nothing is listed');
assert.deepEqual(lapseText(lapse, []), [{ line: 'A commission · due Monday 23 March', under: null }],
  'a commission the ledger lost is still said to lapse');
const [firstDay] = lapse.days;
assert.ok(firstDay !== undefined);
const ringDue = { ...lapse, due: [{ day: firstDay.day, kind: 'ring' as const, ref: 'kit' }] };
assert.deepEqual(lapseText(ringDue, [], (dueToday as StateView).wall),
  [{ line: "Kit's keeping · gives way after Friday 20 March", under: 'If it gives way, Kit starts growing again.', ring: true }], 'a wait lists it as the end sheet does');
assert.deepEqual(lapseText(ringDue, []), [{ line: 'A keeping · gives way after Friday 20 March', under: null, ring: true }], 'a ring the wall lost is still said to go');

// Committing a wait: the days it passed come back, to be shown; ending a slot passes none.
const sentWait = { calls: [] as string[] };
const waited = await play(counterOf(bryonyState), 'wait_for', { target: 'carter' }, async (input, init) => {
  sentWait.calls.push(`${String(input)} ${String(init?.body)}`);
  return json(waitCarter);
});
assert.equal(sentWait.calls[0], `/api/saves/${(bryonyState as StateView).save_id}/commands {"after":0,"kind":"wait_for","payload":{"target":"carter"}}`);
assert.ok(waited.kind === 'moved' && waited.place.passed.length === 1 && waited.counter.day.weekday === 'Tuesday');
const ended = await play(counterOf(bryonyState), 'end_slot', {}, async () => json(endSlot));
assert.ok(ended.kind === 'moved' && ended.place.passed.length === 0 && ended.counter.slot.id === 'afternoon');
const lapsed = await play(counterOf(lapsing), 'wait_for', { target: 'carter' }, async () => json(waitLapse));
assert.ok(lapsed.kind === 'moved' && lapsed.place.passed.length === 4 && lapsed.counter.ledger.length === 0);
const stale = await play(counterOf(bryonyState), 'wait_for', { target: 'carter' }, async (_input, init) => (init?.method === 'POST' ? json({ error: 'stale' }, 409) : json((waitCarter as CommandResult).state)));
assert.ok(stale.kind === 'moved' && stale.place.passed.length === 0, 'a reload after a stale answer turns no pages');

// A wait the rules refuse when it is sent: nothing moves and nothing is said.
const refused = await play(counterOf(bryonyState), 'wait_for', { target: 'cobb' }, async () => json(refusedPlayed, 422));
assert.deepEqual(refused, { kind: 'held', message: null });

// The shop's line for the days comes from the server, one line however many days passed.
assert.deepEqual([waitCarter, waitLapse].map((r) => (r as CommandResult).said.filter((l) => l.id === 'days_passed').length), [1, 1]);

// A chapter skip's own shop line is read at the dawn as an ordinary reply.
// Shipped content cannot skip yet, so the captured carter wait carries a captured shop line in its `said`.
const shopSaid = (keptEel as CommandResult).said.find((l) => l.speaker.kind === 'shop')!;
const carterWait = waitCarter as CommandResult;
const skipped = { ...carterWait, said: [shopSaid], place: { ...carterWait.place, said: [{ line: shopSaid, people: [] }] } };
const skipStep = await play(counterOf(bryonyState), 'end_slot', {}, async () => json(skipped, 200));
assert.ok(skipStep.kind === 'moved' && repliesOf(skipStep.place).length === 1 && repliesOf(skipStep.place)[0]?.line.id === shopSaid.id);
// With no days passed, the same shop line is an ordinary reply (the kept eel at the mortar).
const madeStep = await play(counterOf(bryonyState), 'make', { recipe: 'salt_eel' }, async () => json(keptEel, 200));
assert.ok(madeStep.kind === 'moved' && repliesOf(madeStep.place).length === 1);

// What rides along unseen as days pass is listed in the line's own words.
const step = { id: 'ebba_at_step', speaker: { kind: 'shop', id: null, name: null }, mood: 'worried',
  spans: [{ text: 'Ebba is ', points_at: [], cue: null }, { text: 'at the back step.', points_at: [], cue: null }], figures: [] };
assert.deepEqual(passingText([step] as LineView[]), ['Ebba is at the back step.']);
assert.deepEqual(passingText((previewCarter as WaitPreviewView).passing), [], 'nothing passes unseen on a wait with no figure');

// Ending a slot asks first only when it lets something go: with nothing to lose it is sent as asked, and the sheet comes
// up, holding the preview it was asked on, only when the preview says something goes.
async function ending(preview: unknown, current: () => boolean = () => true): Promise<{ sent: string[]; pushed: PageState[] }> {
  const sent: string[] = [];
  const pushed: PageState[] = [];
  const stack = { push: (s: PageState) => { pushed.push(s); }, top: () => undefined } as unknown as StateStack; // records pushes -- node has no DOM to lay a sheet in
  await endTheSlot(stack, counterOf((slotDone as CommandResult).state), (kind, _payload, _control, after) => { sent.push(`${kind}@${after}`); }, {} as HTMLElement, current,
    async () => json(preview));
  return { sent, pushed };
}
assert.equal((endAfternoon as EndSlotPreviewView).lets_go, false);
assert.deepEqual(await ending(endAfternoon), { sent: [`end_slot@${counterOf((slotDone as CommandResult).state).commands}`], pushed: [] }, 'sent against the log length the preview was asked on');
assert.equal(morning.lets_go, true);
const lettingGo = await ending(morning);
assert.deepEqual([lettingGo.sent, lettingGo.pushed.length], [[], 1]);
// A preview fetched for a counter that has since changed is dropped, with a sheet or without: it is about another slot.
assert.deepEqual(await ending(endAfternoon, () => false), { sent: [], pushed: [] });
assert.deepEqual(await ending(morning, () => false), { sent: [], pushed: [] });
