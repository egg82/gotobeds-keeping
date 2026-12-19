# Decisions: the workings, their minigames and what they cost

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## What the workings cost, and why each cost bites

Nights are the scarce thing; each working's price lands where the player can't ignore it (owner, 2026-11-30):

- **Years** (a keeping or a calling back): the k-th one costs k + 2 years (3, 4, 5…), and a renewal counts as one,
  so renewing early wastes years. At 45 years spent the shopkeeper walks into the marsh, as the bible says everyone
  who does the work too long does. On the way, the cost shows on the shopkeeper's own body: greying in the portrait
  and the mirror, and buying the same tonic as Bryony. The working that reaches 45 is never refused: its price says so
  before the player commits ("This working takes your last years. At dawn you walk into the marsh."), the night goes on
  as any night, and the walk is the next dawn, an ending of its own (design ruling on #217, "The patron who trusts you
  most picks the ending"). Walking into the marsh from overspending is meant to be a choice the player makes with the
  number in front of them, never a surprise (design ruling on #302), so every other working's price says the years
  spent once it is paid ("After this, 18 years spent."). Once two or fewer (`ROOM_SHOWN`) more like it fit before the
  one that takes the last years, it says that too ("There is room for two more workings before the one that takes your
  last years.", then "one more working", then "The next working takes your last years."); said from the first working,
  a countdown would turn the cost into a meter to spend down (design ruling on #315). The server decides when the room
  is said. Both figures come from the price rule in the engine, and the simulator holds them to what paying, and the
  workings after it, then spend.
- **Sleep** (a releasing or a stay-up): a releasing or a stay-up spends sleep, stated before the player commits, and it
  colours the ending as years and memories do. When the next morning is a played day, the shopkeeper also sleeps through
  its counter. A skipped morning costs no more than the spend. A stay-up ("Stay up: costs a night's sleep", owner,
  2026-11-30) is a sleepless night buying an extra night of work; it is offered at night, once a night, buying a night
  slot's 6 hours, and excludes a releasing in both orders: a night spends at most one morning, or one slept-through
  morning would pay twice. The morning then passes as a releasing's does. It is offered only on a night with work that
  can be done tonight, now or once its hours are bought, and a releasing is not that work, since the stay-up rules it out
  (refused `no_work_tonight` otherwise): a morning is never lost for nothing (#746, #974). A back-room card greyed because tomorrow morning is already spent says so on the card, keyed on the refusal code and
  on what spent it (a releasing or a stay-up): "Not tonight. Unthreading has already cost tomorrow morning's sleep." or
  "Not tonight. Staying up has already cost tomorrow morning's sleep." (#974). Every other greyed night-taking card says
  why too, keyed on the refusal code and on `night_taken_by`, the working that took the night's hours: a card left over
  after an unthreading says the unthreading line, after a forgetting, a calling back or a tied-off keeping (a threading or
  a renewal) its own "has already taken the night", and when no night is left at all, "Nothing more can be done tonight."
  A greyed card keeps its ordinary layout and title, and a forgetting short of memories keeps its own line (#974). It draws as Stay up's does, the idle frame on the dark panel at full opacity with light words, never on pale paper, and its reason reads at 4.5:1 or better (pinned by `app/client/render/room/greyed-slip.mjs`). Before the player commits, while a releasing is still owed, Stay up's own line adds "No unthreading tonight after
  this", and an unthreading's adds "No staying up tonight after this" while Stay up is still open (#974).
- **Memories** (a forgetting, Lettice's, day 41; the guided First pays too): each one blanks a jar label, fixed by rule
  and never chosen or random: the remedy made most often so far, ties to the most recently made, named in the
  forgetting's preview. A price you pick becomes "the jar I never use". Forgetting resets that recipe's mastery count,
  the real bite. It is relearned by making it again, at its first-make hours and with its inputs; no timer, no visit
  (the grimoire keeps every fact). It stays on the mortar sheet under its blank label. The forgetting's price says so:
"The label on «remedy» goes blank until you make it again".
- **Where each cost shows** (owner, 2026-12-01): memories as a row of Ebba's jars along the counter top, each a jar from the
  bought icon sheet with a blank paper label on its face and no visible text (design ruling on #691: not a bare box, not over
  the room line, over no button at any width), always in view, a tap on one saying the line `figure.jar` in the choices row ("The label on this jar is blank. You can't think what it held."); sleep as a standing sign banded by total sleep spent (`SLEEP_BANDS`, placeholders), the shop looking
  later at every hour: candle lit earlier and burnt lower, the window darker. The scene clock never shifts and visits
  keep their slots; "four in the morning" is the ending's last scene.

A single patron's way asks for about four to six keepings and callings back; saying yes to every patron asks for about
nine to eleven, and reaches the limit around the seventh or eighth. These are starting numbers: the simulator tunes
them through the game's own rules once the patron arcs exist.

- **Rejected:** costs as a tally that only colours the ending. A toll with no stake gets ignored (Amnesia's sanity,
  by its maker's account), and a limit nobody reaches is the same failure (Sunless Sea's first terror meter).
- **Rejected:** the village's signs of suspicion as the years cost's stages. Those belong to the Assessor and the
  water mark; years show on the body.

## The street sees the years spent

Years show on the body, and the street notices without remarking (design ruling on #637; the bible's "How the street
treats the shopkeeper"). The years spent stand in a band, `YEARS_BANDS`: "first" from 3 years (the first working that
costs years), "second" from 7, "third" from 12 and "plain" from 18 (each the running total after that keeping; 18 is
40% of the way to the walk); below 3 there is no band, and nothing plays. Measured over 40 seeds of each player, the diligent and obliging players reach first grey
by day 22 and plain by day 89 at the latest; the random player, who barely pays, reaches them in 37 and 2 of 40 runs.
A `when` on `years` (`{"years": "spent", "is": [...]}`) reads the band, and reads "none" once a line keyed on it has
come today. One on the years left (`{"years": "left", "is": ["edge"]}`, or `"room"`) reads whether the next working's
price would say the walk or how many more fit (`app/gotobeds_app/engine/standing/costs.py`, `at_edge`, the same reading as that figure); the
ending's close reads it for the years a player kept back ("The ending acknowledges what the player did, then ends").

Each such line plays once a save, and at most one comes on a played day, whichever way it comes: a news candidate
(Hob's and Amos's, declared once on the villager and read before the news of every ordinary visit of theirs) or a
closing, a vignette with a `when` that a done slot takes in place of a draw (the child in the doorway, and Ivy's tea
after one of her visits). Both limits read `State.said`, which holds each line shown with the day it was shown: a line
already there is not said again, and a `when` on `years` reads "none" while a line keyed on `years` was shown today.
The rate is code; no content says "now and then".

A regular may also remark on the shopkeeper's looks once (design ruling on #717): a riding scene (`days.riding`, on the
villager) whose `when` reads `years` and is its own once, as Hob's milk souring is. Bryony's grey hair (`bryony_grey_hair`,
two lines in order) comes from "first", Hob's (`hob_looks_old`) from "second" and Wilf's (`wilf_gone_old`) from "third",
each on that regular's first visit after the years reach the band, and each lists every band from its own up. These are
beats, not news or closings, so they do not write `State.said`; they wait while a years line was said that day, and
the pace check (`app/gotobeds_app/sim/story/pace.py`, `years_failures`) fails any scene on the years that comes in none
of the pace runs (the policies that mark `ebba`); a player who pays years before Gran's funeral sees the plain grey hair
first, so Bryony's Gran-gone remark comes in `waits_for_the_green`, which says yes as the yes run does but pays no years
before the green season (design ruling: a player rule, not tuned to the scene), and the policy test reads the run that
lets Bryony down for the other remarks and that one for the Gran-gone remark.

## Paying years shows on the body

The street's lines come a day later at the earliest, so the cost lands on the body at the moment it is paid (design
ruling on #749, from the fourth playtest). When the tie-off of a keeping, renewal or calling back takes the years spent
into a band of `YEARS_BANDS`, the shop's narration says that band's line (`app/gotobeds_app/content/data/workings/years_marks.json`, a line for each
band but "none"), after the working's own reply and with no cost or choice of its own. A payment that crosses two bands
says only the higher one, and the lower never plays later. The years only grow, so a band is entered once a save: the
lines are read off the state before and after the command (`years_crossed`), written nowhere, and a replay says the
same. The lines are in the shop's voice and speak to the keeper as "you".

## A keeping slackens, then gives way

A keeping in place is paid a year at a time (story bible, Magic rules, "The worker pays"). Its ring hangs tight until
the day its paid year ends, the ring's own date, then slack for four days, its due day first, unless the ring's content names its own `slack`; renewed in those days,
it is due when its date next comes round, and left unrenewed it gives way as the day after its last begins. A ring hung by a visit
was paid by whoever worked it before, so a dead worker's keeping runs to the end of its paid year like any other
(Mother Sedge's), and only such a ring carries a date in content. A ring the shopkeeper is first to tie is dated by the
night it is threaded: it falls due on that date a year on, whatever it was asked for, since "until the wedding" is what
Bryony asks, not a term the magic knows (owner, 2026-12-01). So Gran, kept in February, is still kept in April. The
threading's card says the term before the night is spent ("Holds till «date»", the API's `holds_till`, the day `renew`
hangs the ring for), since a player who asked for a wedding would otherwise learn the real end only after paying the years. A slack ring is renewed from the wall at night as a working of its own, at the next keeping's price; a
tight one offers nothing to renew. A ring the shopkeeper chose to let give way, serving a reply whose `lapses` names it
(docs/decisions/counter.md, "A choice shows what each way costs"), is never renewed: the save records the choice on the ring
(`Hung.let_lapse`), the wall says the day it gives way and offers no renewal, and `Renew` refuses it `no_renewal` (design
ruling, #963: that is the choice the player made). A slack ring whose last renewable night (`holds_through`) falls in the
week strip's week is night work too: the night's list carries it as a slip with the wall's Renew label and price, it is
renewed from that slip, and the wall's bar offers it no Renew of its own, since one action has one place
(docs/decisions/principles.md, "One action, one word, one place"); the back room's "work waiting" step counts that same
set and no other ring (design ruling, #963: renewing is night work, so it belongs where the player chooses night work).
Every slack ring on the wall is a control, lit on hover like the wall's others: tapping it chooses it for the bar's one
Renew, or, for a ring the night's work lists, outlines and brings into view its night slip, wholly clear of the bar that sticks over a phone's page (design ruling, #963: a
playtester found renewing only by tapping a ring by accident; checked in a browser by `app/client/render/room/chosen-slip.mjs`). Renewing is one action on the ring's own screen, with no threading to play: the wall's
"Renew" opens that screen, which shows the ring and a card of the night and the years it takes, and "Tie it again" does it
(design session, 2026-12-06, #644: a cold playtest found four or five years paid on a tap that showed no ring). A releasing that
plays in one tap opens the same screen from the choices row, with the morning it sleeps through on the card, and "Unthread it"
does it ("Let it out" when only part of the keeping is freed). The screen draws the ring's cord as the releasing surface does, every charm in its place and none acting, with the kept
face inside; a releasing that plays in one tap says which charms it takes off (`takes_off` on its case's table, exactly what
`unthread` with no charms removes, and empty for any case the player plays), and those are drawn crossed. The one-way releasing's ring is a plain picture of the keeping being undone: its charms and the crossed ones stay, but no place is framed, captioned or numbered, because nothing is chosen there (keyed on the same `one_tap` field the server decides; design session, #825). A renewal's ring keeps its places and captions. A ring with no cord written is drawn as the wall hangs it. Each of the two screens carries one line of the shop's narration under the ring, saying why nothing is asked (a field on the view, `line`: "You'll tie the same knots again, in the same places." for a renewal, "There's only the one way to take this cord down." for a one-tap releasing of the whole keeping, "You let the cord out. You don't take it down." for one of only part; none on a releasing with a choice in it; design session, #714). Opening the screen costs nothing and "Not yet" holds the focus; the screen is not kept over a reload. New keepings stay threading puzzles and renewals ask no
new answer (owner, 2026-12-01, #304): a ring already tied needs none. Mother Sedge's three rings and
Kit's at Michaelmas renew this way; Wat's February visit, which asks for Kit's ring to be tied, is the keeping's guided
First and stays a threading. Four days because the bible's "within days" is short and urgent, the mock-up's
"renew by Fri" on a Monday says the same, and any four days hold one of Josiah's cart days (Tuesday and Friday), so an
ingredient for the renewal can always arrive in time. It is still a tuning number, set by play. Mother Sedge's three
rings hang slack for one night each (`slack` in `rings.json`): they are renewed from the ring's screen with nothing to make, so
their one night needs no cart day. A stay-up is deliberately left as the way out of their crowded night: a night bought
with sleep, stated before the player commits. Day 47 is not a played day, so a stay-up on night 46 costs the sleep and
no counter; a skipped morning costs no more than the spend.

The bible has Wat's second ask bring more keepings than the nights allow: of Mother Sedge's three rings, one falls due
in 2 days and the other two on the same night in 6 (owner, 2026-12-03). That is the ferryman's on day 42 and the
almswoman's and the miller's girl's on day 46, each slack for one night, so day 46 holds two renewals and one night.
The almswoman's is in the pair because hers is the ring kept for the wrong reason, and the bible has letting the wrong
one lapse free "the night you need for the other two": the diagnosis is what settles the crowd, and a pair without her
would leave the right answer no help (design ruling on #166). Every crowded night of a villager's rings is held to that
by a content test (`app/tests/content_contract/test_crowded_rings.py`): the pair holds the ring whose release meets the
real problem, and dropping any ring of the pair leaves the others finishable. How crowded a run of nights is stays a readout, never a threshold (design ruling,
2026-12-01): the simulator prints it (`docs/engineering/simulator.md`, "Simulator").

How often a slept-through morning falls on a day nobody plays is a readout too, never a threshold: the simulator prints it
per run (`docs/engineering/simulator.md`, "Simulator"), and the design session takes the numbers to the owner.

A ring shows the face of the person it keeps, which is its `kept` field in `rings.json`, never the patron whose keeping it is (`villager`), a holder or anything read from its name (owner, 2026-12-05, #574). Gran's ring keeps Nan, Bryony's keeps Bryony; a ring that keeps someone with no portrait (Kit, Maud, Mother Sedge's three) or a thing (the cottage, a calling back's browband, bell, shawl, ring or dog) has `kept: null` and shows no face. Every ring must say, so a ring without the field fails to load. In the same way a
ring names, as authored fields and never read from its `name`, its `subject`, who or what it keeps as a line says it
mid-sentence as a whole phrase ("the ferryman's keeping", "the mare's browband", "Moss"; no line adds "'s" or
"'s keeping" to it, since a calling back's ring is no keeping), and its `strip`, a short label with no article for the
week strip ("Ferry", "Alms", "House"), which shows "<strip> due" on a ring's last renewable day as it shows a commission's; a ring
without either fails to load (design ruling, #963).

A keeping holds only while someone can't let go: each ring keeps its holders, and when the last one lets go the keeping
ends, whatever is paid. Letting go is authored on the reply or scene where it happens, as a field (Bryony lets go of
the cottage in a scene the day after the funeral). On a reply that owes a remedy, the letting go comes with the hand-over
that concludes it (Wat takes the sleep tea home for Kit when it is handed over, as he is served or when he calls back for it); it never sits beside night work. Both endings are recorded on
the save, so later beats can key on them.

Ending a slot and a wait list a ring giving way on the way, as they list a lapsing commission, and the game never skips
days over a ring that would hang slack on one of them: a skip stops on the first day of the slack window, since a
renewal is a decision and that day is worth playing (owner, 2026-12-01); a ring chosen to give way doesn't hold a skip (#963). It matters most for a ring dated a year out
that falls due inside the long skip before the Nine nights ending; the simulator's chapter-skip check holds it.

- **Rejected:** a ring sagging by degrees over the year. The art has two states, tight and slack, and so does the rule:
  a ring needs tending or it doesn't.
- **Rejected:** replaying the ring's threading case for a renewal. It asked again for an answer the player already
  gave, and it made the three Sedge renewals three puzzles in one week (#317's size plan).
- **Rejected:** offering renewal of a tight ring from the wall. Early renewal buys nothing, and the wall offers only
  what does something; a patron can still ask for it, as Wat does.

A releasing's night card, and the screen or board it opens, name what that releasing lets out (design session, #1167: a
playtester who chose to let out one of Maud's days was shown "Unthread Maud's keeping", and went to the grimoire to check it
wouldn't undo the whole). One that frees only part of its ring carries its own words (`card` on its case in `unthreadings.json`:
the button, the heading it opens, and the words of the promise to do it), as "Let out Maud's years" opens "Maud's years". One that frees the whole ring
is named by the ring, as "Unthread Kit's keeping", even when earlier ones let the ring out first. Which of the two a case is
comes from its data, what it frees against what its ring holds, and the content check refuses a partial one with no words
and a whole one with them. The server chooses the button, heading, line and action together, so a card and its screen agree.

A ring that can give way says plainly what comes back, in a `gives_way` line of its own in `rings.json`, needed with its `due` and refused without one (design ruling, #1184: a cold playtest let the ferryman's keeping lapse and learned only from a visitor that the ferryman had died). The renewal's slip, its ring's sheet and the End sheet's "Lapses" row (and a wait's) show it; a releasing's sheet does not, since releasing is not giving way, and a ring once an ending is fixed says nothing, since it holds. Kit's line does not name the cough, because the cough comes back whether or not the ring is renewed; the almswoman's does not hint at the wrong reason her ring was kept; and the line says nothing of the endings.

## A releasing is paid in the morning it sleeps through

A releasing (unthreading a keeping) takes the whole night, like a threading, and spends sleep: when the next morning
is a played day, the shopkeeper sleeps through its counter slot. That is fine only because it is foreseen (owner, 2026-12-01): the unthread's
commit preview says so in those words, "You'll sleep through tomorrow morning", and names who that morning would have
brought. A slept-through morning is shut the way a slot the calendar closes is, and every check of whether a slot is
open asks both (`slots.is_shut`): it has no hours, it passes on its own, and its visitors come in the afternoon
instead, ahead of the afternoon's own, so nothing is lost unannounced. A releasing that leaves nothing held ends the
keeping and takes its ring off the wall; a partial one, "like letting out a hem" (story bible, Abner), leaves it hanging.
The kept can ask for their own keeping undone (Gran, at the back step): an ask visit may owe a releasing, with one pick,
since letting the visitor go is the other answer. A releasing ties no one (story bible, Magic rules, "Does releasing
tie?"), so no asker is recorded. Gran's releasing is Bryony's real problem met ("to keep Gran without having to grow
up"), so it raises Bryony's trust by the real-problem amount, through the reply's `credits`, and she says she knows at
the fair. Left undone, it moves nothing: Nan keeps no trust, and neglect never takes Bryony's away (owner,
2026-12-01).
For `docs/decisions/days.md, "A deadline falls where the player can act"`, a commission owing a releasing needs an open night, as one owing a ring
does, and the simulator counts a slept-through morning as closed; the loader cannot, since the player chooses the night.

The puzzle is the mock-up's: charms come off a ring one at a time, the cord closes up behind each so neighbours change,
and each subject's fate settles for good the first time the cord stops holding it, freed or lost. Each charm off is an
hour of the night's sleep, pencilled with the plan, up to the case's hours; the solver holds those hours to the fewest a
releasing needs, so a wasted hour shows. Whatever the plan, what is paid is the morning.

A keeping released a little at a time is one ring across every visit that lets it out (owner, 2026-12-01, on Maud's).
Its whole cord is written once in content, and each releasing opens it as the save left it: the charms taken off earlier
are gone, and the subjects freed earlier start settled and count as met. So each case's goal frees every subject the
earlier ones did, and its hours are never authored: they are the fewest charms a winning plan takes off from the cord as
it hangs, one function the preview, the command and the checks all read, so a visit missed earlier makes the next night
cost more, and the preview says so. The content check plays each case from every start the earlier cases on its ring can
leave, each missed or released by any winning plan, so no missed visit leaves a later one unsolvable. A case whose
visits all wait on an earlier releasing on the ring having been done is played only from starts after it, since it
can meet no other.

Only the visit's own charms are in play. The ring stays one object, drawn whole on every visit (owner, 2026-12-01, on
Maud's). A charm on a cord may name the subject whose visit it belongs to (`of` in `unthreadings.json`); one without
belongs to the whole ring. In a releasing,
a charm is live when it belongs to the whole ring or to a subject the releasing frees. Another visit's charm is inert:
drawn dimmed, it can't be taken off, it does nothing, and it keeps its neighbours apart as an empty place does in a
threading. A subject only inert charms name stays held, out of this night's reach. Once a subject is freed, its charms
are gone from the cord on every later visit, drawn as empty sockets. The solver plays only live charms, so no case can
depend on an inert one, and the ceiling counts live charms. A missed visit's subject is freed by the next releasing,
as before, so that releasing's live charms are every unfreed subject's it frees.

Maud's cord has ten places, each charm marked as one visit's but the feather, which every visit needs. Each
releasing takes off at least one charm of its own, and at her last visit only Maud's own charms are left; a ring of
three always has the free beside the name, so that visit needs four (name, hold, free, root): four names, three
earlier removals and three more make ten, so the releasing's `MAX_PLACES` is 10 (owner, 2026-12-01, once the ten-place
ring was rendered at 360 and 390 wide and read: every socket distinct, live charms apart from dimmed and gone ones, tap
targets at the 44 px minimum). Round the cord from the top: the feather, then each visit's hold and name in visit
order (the doorstep stone and the taper, the wedding ring and the gate nail, the silver ring and the hand mirror, the
porch lantern and the ribbon), then Maud's fen grass beside the feather. Served in turn, each visit takes off its own
hold for an hour, with three live charms and four on the last. The guided First takes off the doorstep stone; the
lead token has no place on this cord, since silencing the feather leaves her nights unheld at the start. After two
missed visits her years' releasing frees three subjects at once with seven live charms (three names, three holds, the
feather), and that count is forced: each of those visits needs a name and a charm of its own to take off. It is the
one row of the unthreading size plan over its ceiling ("Each working's case sizes follow a written plan", above).

- **Rejected:** sending a slept-through morning's casual visitors to another day (owner, 2026-12-01). Coming that
  afternoon is simpler, loses nothing, and keeps a trade visitor's goods on the day the supply calendar showed ("Every
  shown number comes true").

## A calling back is a sealed bottle

A calling back is the layered witch bottle (design doc, the minigames paragraph; the mock-up's "A layered witch
bottle"), sealed at night for a commission whose reply `calls` a calling case. Items go in as layers, each acting on the
layer beneath it, read from the bottom up: a call replaces whatever is beneath it and comes angry; the braid narrows
it, the mirror turns the living back, honey makes it gentle, salt blocks the layer under it. The reading says what the
bottle would call after every layer, so trying costs nothing; a bottle that calls the wrong thing is refused at no cost
and the player tries again. Each commission authors its own items and goal (#86), and the solver holds a case's
layers to the fewest a calling needs, as the releasing's hours are held to its fewest charms, so a wasted layer shows.

A case may carry `laid` layers (#838): item ids already in the bottle when it opens, bottom first, someone's attempt
that the player repairs and cannot take out (take-out is refused `laid_layer`; the page draws them locked and Start
again leaves them). They count toward the case's `layers` ceiling and the case must leave room for at least one more.
Everything the solver counts begins with them: its bottles and winners include the laid prefix (so a cross-case check
compares whole bottles), while `fewest_layers`, the layer-to-spare check and a guide's steps (the derived walk too)
count only the layers added on top. A laid layer uses up no stock, and the reading is unchanged. What the laid layers
make possible is a block: salt can win only when something laid sits above a call that cannot be left out, which no case
without `laid` can show. A sealed plan, an everyday bottle's `Daylight` plan included, carries the laid layers, so
sealing is unchanged.

It costs what a keeping costs (story bible, Magic rules, "The worker pays"): the whole night and the next keeping's
price in years, recorded `"calling_back"` so it sticks the water mark. The years are named before the seal, by the
same `keeping_price` the command pays by. What is called back is still kept, so it hangs a ring on the wall with no due
date: the water holds it, it never slackens, it counts toward the spread and it can be released, and the ring records
the case and the night for later beats and endings (design ruling on #99, which rejected a separate record beside the
wall).

Sundew lets a call reach the taken in the fen, Jory and the drowned among them (design ruling on #99, from the
forager's). It works from beneath: "the taken in the fen answer only with sundew beneath", so a call laid over sundew
reaches past the third post and one with sundew above it does not. It is stock, used up by the seal; sealing without
it is refused before anything is paid, and the simulator fails a calling owed with no way to bring sundew in before it
falls due. The first time a fen subject shows in a bottle is Wat's guided First, which puts the sundew under the call.

The guided First is Wat's, on day 150 when he trusts the shop (`docs/decisions/trust.md, "Per-patron trust, no global meter"`): an ask visit whose
one pick owes the calling. Two layers, the call and honey on top, on his drowned mare's browband, which he loves
because it was hers, since a calling back works only on what the asker loves. It pays its full price and hangs its
ring like any other, and the step before the seal names the price. Its lines are drafts (`"source": "draft"` on the
case, as on every content entry).

A teaching missed is offered again (design ruling on #268): nothing in the fiction ties Wat's teaching to day 150, so a Wat
whose trust is not close that day, or whose offer was passed over unanswered, makes it on his fourth visit's day, 246,
when his trust is close then. It is a second time to qualify and no way around trust: lost trust still loses the calling
back. A taught offer or a declined one is never made again. It is a second visit, `wat_teaches_again`, placed on Wat 4's
day, in its afternoon, and `unannounced` because its `when` names a trust band and a beat still unmet, which a visit the calendar lists may
not. The afternoon is so Kit's sleep tea can reach Wat before it whichever way it comes: as he is served when the shop
has it, or at his call-back when it is made after; an offer in the morning would come before any call-back (design
ruling on #385). None of his lines that day names the morning or the hour. Its field `second_chance_of` names the first offer, and `stands` (`app/gotobeds_app/engine/passing/stood.py`) reads that beat as the
second offer's once it has a result, so what waits on the first (Wat's way, whose finishing piece is written when either
is taken) holds for both, and the route floor's let-go of day 150 is covered by it. The guided First is due on day 249 and stays callable through day 255, inside the year and well ahead
of the next played day. Hob's Moss stays keyed on the First sealed by day 162 and Bryony's reed cuts with it, so a late
teaching skips both, and Ivy's ring and Amos's bell with them (below): regulars lose nothing. A declined late offer is echoed by Josiah on day 276.
The simulator's branch check steers the second offer from a first one left, and from one unmet by holding Wat's trust
short of close on day 150 (`trust.short_aims`); either run takes the second offer, so its calling back is taken on too.

Abner's release of her years is offered again the same way (#286): `abner_years_again`, an ask visit on day 215 whose
`second_chance_of` is Abner 3, a diagnosis. It comes while Abner 3 stands left unserved or answered with a remedy that
does not meet her real problem (`stood.missed`), never after a refusal, and releases her years as Abner 3 does. Once it
has a result `stands` reads Abner 3 as it, so Maud's later visits read the make-up; left or turned down, her years stand
`left` or `declined` and she goes back to the water. Everyone else is all right does not ask for her years: Abner's
fate there is met by her changing or by the water (#310).

Wat 3's release of Kit is offered again the same way (#310): `wat_kit_again`, an ask visit on the May fair's morning
(day 89, the first played day after Wat 3 falls due), after Kit has run past in last year's boots. It comes while Wat 3
stands lapsed or answered with the tonic or the nerves draught, never after a refusal, and re-offers asking Kit and
releasing him whole, so Wat's fate in Everyone else is all right has a second visit. It is worth 3, what Wat 3's release
is worth, as every make-up is worth its original. Left, Wat 3 stands `left` and Kit coughs by Michaelmas as before; turned down, Wat says so on day 120
(`echo_wat_kit_again`); served, he answers what he paid that day. The simulator's branch runs steer a second chance `left` so a
first missed stands missed.

- **Rejected:** placing the one visit twice. Each visit is placed once, and its day anchors `after`, the echoes and trust
  settling.

The First stays callable after its commission lapses (design ruling on #225: Wat leaves the band with you). The lapse
costs what any lapse costs and the visit's result stays `"none"`; only the working stays on the night listing, with no
due day, and runs as the guided First. Calling it late records the same result an on-time First does, which is what
the dog keys on, so there is no new field: the listing is derived from that `"none"` and the reply's `stays_until`
(`app/gotobeds_app/engine/back_room/call.py`). A late call moves no trust and pays nothing, since the lapse already settled both. Called back after its day, `wat_teaches_calling` and `wat_teaches_again` play no "you broke it" scene, rightly, since he did get what he was promised, only late (design ruling on #1219). Its reply is the same one an on-time call says: the said lines look the owed entry up on the ledger and the stays (#1018). A server error on a seal (a 500, or any 5xx but 503) is not a refusal: the surface keeps the plan and says "Something went wrong. Try again in a moment.", with no shake; a 503 `save_unavailable` says the shop is closed for now. The line does not say nothing changed: `post_command` writes the command in one transaction (`SavesService.append`), so a fault before or inside that write leaves the save as it was, but a fault building the response after the commit leaves the command kept (`app/tests/api/bottle/test_command_fault_http.py`), and the retry answers stale and reloads. It stays through the night of day 159, not 161: the calendar
shows each day for certain two days ahead (`CERTAIN_DAYS`), so a call on day 160 or 161 would change the shown day 162,
and `check_whens` counts `stays_until` as the last day the First can be open. One who never calls it gets no dog, which
the wall shows. Once an ending is fixed it is listed no more, as no working is ("Once an ending is fixed, play is its
own scenes").

The End sheet says what the stay does (#810). The night the commission falls due it is a lapse as always (it leaves the
ledger, records `"none"`, costs what a lapse costs), but the preview lists it as a `"stay"` with the last night, shown
as a let-go line and not under Lapses: the object is not lost yet. The night after the last night the object goes: the
preview lists it as `"stayed"` (`stays_gone`), shown under Lapses, and records no result, since the lapse was recorded
when the commission fell due. Both come from `staying()` and the reply's `stays_until`, the listing the night work
uses, so the sheet cannot disagree with it.

The first fen calling is Hob Dunnage's, on day 162 (#195): Moss, his collie, went into the fen after a strayed heifer.
Hob farms next to Wat, so he hears that Wat taught the shop; the visit comes only once the guided First was sealed, a
`when` on `wat_teaches_calling` standing `browband_called` (design ruling on #224: a player whose First lapsed has never
used the bottle, and a minigame's first use is simple and fully guided; a lapsed First can still be called late, above). Hob is a regular, and regulars offer no terms
(`docs/decisions/trade.md, "Patrons pay on terms"`). Each calling brings one new idea: this one is sundew, so its bottle is the call and honey over
it, as in the First, with sundew beneath and the one-step sundew teach: three items, the second step of the ramp below.
Narrowing waits for the next calling. So that the sundew can always reach stock before the calling falls due, Bryony stops by the
same afternoon on a trade visit gated the same way, and Hob's last line names her. With neither sundew nor a sleep tea
in stock, the afternoon's four hours still cover the herb bed, a sleep tea and the asking (2 + 1 + 1 once sleep tea has
been made before; a shop that never made it still holds the opening valerian, so 2 + 1), and the sundew arrives two
days before the calling falls due.

After Moss, three regulars bring callings-back of their own (design ruling on #302), each an ask whose one pick owes
it, due in four days, with no terms, turned down with an echo, and no ending reads its result. A calling back works only on what
the asker loves, so each asker says so in plain words. The bottle's items rise 3, 3, 4, 4, 5 across the five, against
its ceiling of 6:

- **Ivy Pask's wedding ring**, day 185 (`ivy_ring`), thrown off the landing stage on the night of her husband's funeral.
  It comes back as it went in and never tarnishes. Its idea is narrowing: the landing-stage water calls up everything
  the landing stage took, and a braid of her hair narrows the call to her ring. The bottle plays unguided: the rules
  panel and the live reading show the braid.
- **Amos Rook's church bell**, day 215, the afternoon of his pear (`amos_bell`): it fell from the tower into the mere in
  a flood years ago, and the church has had no voice since. Called back, it rings the same note for ever. Its idea is
  the mirror: the mere water calls up the bell and the living eels in the mud below the tower, and a mirror turns the
  living back. Its bottle plays unguided too.
- **Josiah's late wife's shawl**, day 261 (`josiah_shawl`), the cart day nearest 260, taken into the fen by the wind. Its
  bottle brings no new idea: sundew beneath, and a thread from the shawl to narrow the call, unguided. It comes back
  kept, and nothing kept leaves the fen, so he cannot take it home to Coldhythe: he leaves it at the Five Bells, and it
  never comes into the shop. That is shown here before any ending relies on it. Being kept, it is a ring on the wall
  like any calling back, held by him. So that the sundew can always reach stock, Bryony stops by that afternoon gated
  the same way, as she does for Moss, and Josiah's last line names her. She comes whether or not the salve is there: with
  the one reed salve still in the shop she asks for it (`bryony_fen_edge`, when no other trade has taken it); once Wilf or
  her July ask has, she calls with nothing to trade (`bryony_fen_stop`, a scene marked `stops_by`), the calendar lists her
  either way, and the sundew can be asked of her at the counter. Neither echo of the fen trade follows the stop. Her July
  ask (`bryony_reed_cuts`) when Wilf already has the salve is meant: it is where that choice comes due, as Ebba's note on
  the jar warns, so it is not gated the way October's is (design ruling on #1228).

All three key on `wat_teaches_calling` standing `browband_called`, the condition Moss uses, so a First called late by
day 159 brings them, and a late teaching on day 246 skips the ring and the bell, which come before it, and brings the
shawl, since `stands` reads the first offer's beat through the second once that has a result.

The guided First stays at three items, though the ruling's ramp starts at two: a two-item, two-layer bottle has two
orders and one wins, half of every bottle, which the solver's no-shortcut check refuses (`MAX_WIN_SHARE`), and only the
owner loosens a check. The design doc's "two bottle layers" are the First's layers, which it has.

- **Rejected:** recording what was called back on its own list beside the wall. One state, one representation: a
  called-back thing is kept, and every keeping is a ring.
- **Rejected:** sundew acting on the call beneath it, as every other layer does. The ruling has it beneath the call.

## Every working has an everyday form at the counter

Every working has an everyday folk form, done at the counter for an ordinary customer. Vessel, room and cost tell the two
forms apart: the folk form never asks, never uses the fen and never confirms an effect. The bottle comes first, as one
slice; the knot, the untying and the herb-burning forms follow once it has been measured and cold-tested (design
session ruling on #594, approved by the owner on the condition that it is done well).

An everyday bottle is a witch bottle case marked `everyday` in `app/gotobeds_app/content/data/callings.json`, played through the same rules and
solver, with no new system. It is a pick of an ask visit whose reply's `daylight` form is a `bottle` of the case; that pick is sealed at the
counter by the `daylight` command, never chosen (`app/gotobeds_app/engine/counter/daylight.py`). It is served as an ordinary
customer's remedy is, on the spot, in the morning or afternoon, for the flat serve hour (`SERVE_HOURS`). It costs no
years and no night, hangs no ring, opens no commission, records no asker and so ties nobody. The visit concludes on the
reply as a serve does. Letting the visitor go is a plain `next`: an ask that only makes up a bottle is a customer's
errand, not an offer, so it has no decline and needs no echo (`Visit.is_offer`).
Letting an ask's visitor go, or ending the slot with them still at the counter, reads as an answer when the trouble has an ordinary cause the charm does not touch (Hob's cream, Ivy's moult): the exit line has them take it that there is no bottle, and a second pick that names the real cause is rejected, since "Being right never unlocks a special dialogue line or extra option, because a conspicuous choice gives the answer away" (`docs/decisions/principles.md`, #1187).

No two bottles share an answer (#838): the content check `same_answer` (`app/gotobeds_app/content/callings/checks.py`)
compares every pair of calling cases, night and everyday alike, by their winning bottles read as item kinds bottom first
(the laid layers included), and refuses a pair with a bottle in common. The sims met all 55 pairs of the eleven cases
together in at least one run, so no pair is left out for never meeting. A case may say `repeats: "<case id>"` to keep one
pair on purpose; it exempts only that pair, and a `repeats` that names an unknown case, or one it no longer shares an
answer with, is refused (`unknown_id`, `stale_repeats`). It reads clean winners only, as `MAX_WIN_SHARE` does: a side
winner (below, "A working may win with a side effect") is not the case's answer, so the shape of Mrs Cobb's bottle without
the pins matching `tom_door`'s clean answer is not a repeat (design ruling on #969). The shipped repeats are `wat_browband` after `wilf_step` and `ivy_ring` after
`tom_door` (a night calling that is the glass bottle's first use of an idea an everyday bottle already taught, and canon
that cannot be rewritten truthfully), and `ivy_hens` after `cobb_doorstep` (a deliberate ruling: every
gentle daylight shape is taken, the lines differ, and it sits beside the `ivy_ring`/`tom_door` and
`wat_browband`/`wilf_step` repeats). The rest differ by shape. Hob's dairy is angry, an ill wish turned back on whoever
overlooked the churn with the pins and no honey (honey sends it back gentle: the folk rule says so); Josiah's stable
opens with his sister's water and chestnut already in the crock (`laid`), so the way to win is salt over the chestnut,
then the pins and the honey, and the request names her start so the laid layers are someone's attempt the player repairs.
A daylight goal that reaches only a harm may be angry: it is the ill wish sent back, never a person named.

Every daylight form shares one counter command and one reply field: `Daylight(visit, plan)` and the reply's `daylight`,
`{kind, case}` (design ruling on #660). The kind is a field, so the bottle was moved onto it first and the knot and the
smoking follow as data: a reply naming the kind and a case, plus the kind's entry in `FORMS`
(`app/gotobeds_app/engine/counter/daylight.py`), with no new command, reply field or refusal. A stored log from before
holds the bottle as `bottle`, which `from_wire` still reads as the same command. What every kind must meet is
checked once (`app/gotobeds_app/content/daylight/checks.py`):

- A daylight form works on a harm, never on a person, an animal or a thing: every subject its case's goal reaches has
  `kind: "harm"` (a bottle subject's `kind`, which is `thing` unless the case says; the ill luck on a dairy is a harm, the
  dairy cat an animal). A `side` subject may be an animal or thing of the asker's household, caught only by a worse
  bottle, never a person (design ruling on #969). The goal never reaches it and nobody aims the bottle at it: the loss is
  an accident the reading shows before the seal. The check reads the goal only, so the side is exempt by its field and
  nothing else is.
- A form displaces an ordinary customer (design rulings on #660 and #657). It still spends its serve hour, and the slot
  that places it draws one customer fewer than its `customers` count writes, never fewer than none
  (`app/gotobeds_app/engine/counter/customers.py`, `wanted`, the one home of a slot's count), so no day's data has to remember to lower it. The
  content check is a ceiling on the worst a day could be written: a slot's written customers plus its forms are no more
  than the busiest slot of any played day writes (3 in `days.json`), read before the draw displaces anyone (design
  session on PR #694). The six bottle days place theirs on afternoons where no customers are written, 1 against 3, so the
  rule holds for them as they stand and no draw changed. The reason: the counter never
  grows, and the playtest found a crowded counter rote. The design session accepted this form of the rule (customers
  plus forms in a slot no more than the busiest slot any played day has).

A miss at the counter is refused `uncalled`, free and unrecorded, and the reply's `daylight.miss` line is said by the
asker (`docs/decisions/principles.md`, "A refused seal at the counter is the asker's to answer"); the engine's signal is
`MISS` in the `Daylit` protocol (`app/gotobeds_app/engine/world.py`), so a new kind raises it and the same field and
check serve it.

The knot is Ring threading's daylight form (#657): an everyday threading, a case in `threadings.json` marked
`everyday`, played through the same rules and solver and tied at the counter by a reply's `knot` daylight form. Its
subject is the harm, never the person: a sprain thread names the sprain, holds it and roots it; the keeping holds a
person, and the knot holds the ill (design ruling on #657). The nine knots are the thread itself, said in the
narration; the places are what goes on the thread and keep `MAX_PLACES` like any ring. It hangs no ring, so a content
ring never names an everyday threading, and the result it records is its reply's key
(`app/gotobeds_app/content/threadings.py`, `check_knots`).

Every daylight knot is tied on an open thread with two loose ends, so a place at an end has one neighbour and a holder or
rooter there acts one way only; the keeping keeps the closed ring, and its wrap-around neighbour is what the night
teaches (design ruling on #713, from the third cold playtest: the keeping read as "a solved puzzle on a darker board").
It is a topology flag on the one cord rule, not a second rule: `Case.open`, set from `everyday`, read by `read_cord`
through `neighbours`, and a knot's rings are the same up to reversal only, since an open thread cannot be turned
(`app/gotobeds_app/minigames/ring/rules.py`, `solver.py`). Unthreading reads the cord left on the wall and stays closed.
No daylight knot is placed on a day from the day a visit asks for a threaded keeping through its `due_in_days`
(`app/gotobeds_app/content/placement/checks.py`, `knot_in_keeping_window`), so the keeping's first solo play is never the
day of a knot. The open thread is the knot's own teaching: the guided First puts the name at an end, where one holder
beside it is enough, and the rooter's work comes in the later knots.

Four knots ship, in teaching order, each an afternoon ask on a day already played that writes no customers in the
afternoon: Susan's sprain thread, asked through Wilf after the ice (the guided First, the day after the walk plus 13,
day 20, two days before Gran's keeping is asked), Wilf's wart thread from the lode (a second charm that frees, day 120), Hob's sprain thread at haysel (the lead
shot, day 150: no played day falls in late June, and the almanac's July still has the hay on the washes) and Agnes's
first wart, only once `agnes_walks_home` was seen (all of them combined, day 185). Wilf and Hob are counter regulars, so
the day that brings one draws its morning from a pool without him; days 120 and 150 write two morning customers, not
three. The surface is the threading's, over the counter by day for the hour, committing `daylight`. A ring
that does not hold is the knot's miss: refused `uncalled`, and the asker says the reply's `daylight.miss` line. The
three unguided knots carry one each; Susan's guided First can only be tied right, so, like Wilf's guided bottle, it has
none. Like the folk bottle, an unguided knot shows no live verdict and its Tie off is never greyed.

Each unguided knot records two accepted outcomes, a rooted tie and a loose one (#968; design ruling after playtest 6,
where every unguided knot had several winning ties that all recorded one outcome). **Rooted** means the earth's charm
sits beside the name, so the goal's reading is `SubjectReading.rooted`; **loose** means the knot holds with no root
touching the name. Neither is a miss: rooted is the better tie, loose the worse, and the outcome follows from the tie,
never from a roll or from text. It is `holds` split on that field, `{"fast": {"loose": id, "rooted": id}}`, parsed into
`Case.holds` (the loose or only outcome) and `Case.rooted` (`app/gotobeds_app/minigames/ring/parse.py`, `model.py`), with
no second system and not `Case.side`, which is for a second subject. The two ids must differ (`holds.fast.rooted`,
`same_outcome`); the solver needs a rooted and a loose winner for each split verdict (`unreachable_hold`); and
`check_knots` refuses an unguided knot whose rooted and loose winners would record one outcome (`one_outcome`), a reply
keyed on anything but a case outcome (`outcome_mismatch`) and an outcome with no reply in its visit (`outcome_unreplied`).
The counter says the reply of the outcome recorded, not of the pick. Rooted plays the lines the knot had; loose keeps
the tying narration and has the asker notice in their own voice, never saying "wrong", and a later echo where the ill
partly comes back; echoes that don't care key on either outcome. The goal line states the better tie, so nothing is
sprung later ("Hold Wilf's warts in the thread, and root them so they stay buried with it."). The guided First
(`wilf_sprain`) keeps one outcome: it allows one tie per step. Recounted with the solver, winners rooted/loose:
`wilf_warts` 6/6, `hob_sprain` 2/8, `agnes_wart` 10/30.

The page tells the two kinds apart without being told. The everyday bottle is the tall brown crock (Hometown's town
sheet, cut by `tools/assets/specs/props.py`) on the front counter by day; the calling back is the glass bottle on the
back room's planks. A household's own water is the item `own_water`, drawn as a stoppered clay jar, so it never shares
the blue glass bottle that is Wat's landing-stage `water`. The everyday surface reads what the bottle catches, in folk words ("Catch the damp at Mrs Cobb's
door and nothing else, gentle"), never what it calls or who comes, and its price is the hour. Item rules say "folk say".
Each result line leaves the effect open, and no customer line uses "call", "the water", "the marsh" or "keep" in the
calling-back sense: that is checked in review, by a word list a writer reads, never by a gate on prose.

The knot is told from the keeping by its vessel too (design ruling on #697). It is drawn as a thread lying on the counter
seen from above, so nothing pulls it down: one thin slack line across the surface, each stretch between places hanging a
little below its chord by an amount fixed per case and stretch (never random per draw), with the places along it in order,
the first near its left end and the last near its right, and a loose end trailing down past each end place. Nothing is laid
out on a circle (design ruling on #713: on a circle the open thread read as the night's ring with a gap). A caption sits
above the end places and alternates down the line, so none touches the thread or another caption (checked in a browser at
1280 and 390, `app/client/render/knot/look.mjs`). It is in the asker's own thread colour only where the case's own charm is the asker's thread (`thread` on the
case, `#rrggbb`; Wilf's stocking wool, and not Hob's, whose dairy cloth is the page's default colour), otherwise the page's
own. A charm sits in a tied knot on it with its icon hanging from the knot, never in a round medallion. The keeping's
closed white circle and the amber held glow are the night keeping's alone, so a knot draws no amber stretches. It draws
the root in the picture instead (#968): where a root acts on the name beside it, the stretch between the two knots is
whipped round in the earth's colour, as the keeping lays an amber stretch over an act, with no verdict text and no status
line, so a rooted and a loose tie look different on the thread and say nothing. The places
stay positional for the rules. It is drawn in code by the counter variant (`app/client/src/threading/draw/knot.ts`); the
keeping's drawing is unchanged.

The content check holds the data: an everyday case has no `reach` item and no subject in the fen, no `ring`, is made up
only by a reply's `bottle` daylight form, never owed by a reply's `calls`, and records its reply's key
(`app/gotobeds_app/content/callings/checks.py`). The sundew and the fen's waters stay with the calling back, so Wat's
First on day 150 still brings in the fen as its new idea: its guide now calls it the first bottle for the water and
names the two things that differ, the waterline and the price.

The smoke is Forgetting's daylight form (#658): a forgetting case whose herbs hold an `effect` ("sweetens the air") where a
night forgetting's hold a `memory`, one reading to a case, played through the same rules and solver and bound at the
counter by a reply's `smoke` daylight form. The household lights it at home, so the keeper only binds it (the commit is
"Bind the bundle"); it fires on a harm, never a person, so nobody forgets anything and it costs no memory. A smoke spares
one herb (the unwanted effect: the rue that must not catch) or names one `wish`, never both and never neither (design
ruling on #969): a wish is a herb the asker would rather keep from the fire, so a plan that burns it wins worse, with its
own outcome, reply and echo (`wish_kept`, `wish_lost`). It is never owed at night (a reply's
`forgets` naming one is `everyday_forgotten`) and records its reply's key
(`app/gotobeds_app/content/forgettings/cases.py`, `HearthSmoke`). Four ship, each an afternoon ask first in its slot on a
day with no other afternoon beat: Wilf's sickroom for Susan (the guided First, day 54: sage, rosemary and green rue
in a triangle, the rue wetted so it will not catch), Lettice's back room for Josiah (unguided, day 247: four herbs, a
bog myrtle that catches only from the rosemary and passes only to the sage), Amos's own room for his ague (unguided, day
254: sage, rosemary and angelica to burn and a bog myrtle that catches only from the sage, his `wish`, since he blames
its smoke for headaches: twelve winning plans of eighty, nine keeping the myrtle and three burning it, any burning herb lit), and Ivy's room for her feverish cough (unguided,
day 268: sage, rosemary and a dry bog myrtle to burn, and a green sprig of bog myrtle a neighbour pushed in, which
catches from nothing, passes fire only to the dry myrtle and must not burn; four winning plans, all lit at the dry myrtle, since nothing but the
sprig can pass fire to it). The twin rule for smokes reads each winning plan as the kind and role (burn, spare, wish or free)
of the herb lit, the herb wetted and the two herbs at the ends of the thread cut (`smoke_twin`,
`app/gotobeds_app/content/forgettings/shapes.py`); kind alone would make the shipped Wilf and Bells smokes twins, both
lighting a reed, wetting a reed and cutting nothing. Under it a spare reed is always used up (wet it, cut nothing, and the
plan still wins), so every new smoke spares a bog myrtle and needs its own kind of herb lit: reed that burns, myrtle that
burns, or a reed that is free. These four hold the first two and the last is open: one shape is left after them. The rue is green, a damp herb that catches and
smoulders, never moss, so "damp moss never burns" and the Wet action hold for every case. "Never after a death" is the
custom's own condition (someone alive and ill) and needs no `when`: neither sick person dies on any route. Like the folk
bottle and the knot, an unguided smoke shows no live verdict and no goal line (the asker says what the room needs and each
herb's rule says what its smoke does), its Bind is never greyed, and a miss is the asker's to answer. The surface's state line says "When it's lit at home": it names nobody, so it holds for whoever lights a shipped
smoke.

Six bottles ship, in teaching order, each a regular in their own voice: Wilf's for his mother's step (the guided First,
day 10), Hob's dairy step (the bent pins, day 30), Tom's new door (the shaving that narrows
it, day 46), Josiah's stable step (a chestnut that catches the horse is the trap, day 89), Mrs
Cobb's doorstep (day 176) and Ivy's hen-house (day 215), the last two combining what came before. All are afternoon
beats on days already played, placed where the customer draw keeps its count. None waits on another: a missed First
costs nothing, and each later case teaches its own new idea.

- **Rejected:** reusing `call_back` at the counter. Every reader of it (the night listing, the price rules, the
  simulator's harmful and back-room work) treats it as night work, so an everyday form is its own command, `daylight`.
- **Rejected:** owing the bottle on the ledger and handing it over through set-aside. Nothing is promised and nobody is
  tied, so nothing waits: the customer stands at the counter while it is made, as an ordinary customer does.
- **Rejected:** keying later bottles on the First made, as Moss keys on Wat's. A calling back's First pays years and
  must be learned before the fen; a missed everyday First would have cut the whole slice for nothing.
- **Rejected:** Lettice's bottle for the Bells' kitchen girl: her arc is crowded, as the review allowed.

## A forgetting is a bundle burnt, paid a memory per herb

A forgetting is fire spreading through a bound bundle at the hearth (design doc, the minigames paragraph; the mock-up's
"Burning Lettice's bundle"), burnt at night for a commission whose reply `forgets` a forgetting case. Each herb holds
one of the asker's memories. A memory bundle binds one dry sage (#1128): one reed piece that every solution burns is sage, so the
burn spends one sage whichever way the bundle is solved. Sage was the bed's only unused plant and the herbals hold it good for the
memory. The mechanic is reed's, so no puzzle changes. Dry reed burns and passes fire along every thread tied to it; bog myrtle burns one way,
catching only from the herb behind it and passing only to the herb ahead; damp moss never burns. Before lighting, the
player may wet one herb, which will not catch, and cut one thread, which fire cannot cross. Every herb that burns is
forgotten. The case says which memories must go, which must stay and, if there is one, which the asker would rather
keep. The reading says what the fire would do after every pencilled choice, so trying costs nothing; a plan that does
not forget (lit on moss or the wetted herb, burning a memory that must stay, or leaving one that must go) is never
offered and costs nothing. One thread is cut at a time: cutting a second ties the first again, and that is not silent (a refused or
undone action is shown): the closing thread's knot shakes as a refusal does, and the rules panel says so (#978). It gets its own soot-black ground, herbs laid loose and bound in black thread, so it never
reads as a cord.

Each herb has an authored place on the hearth (`at`: across as a percentage of the bundle's width, down in em), so a
bundle reads cleanly instead of being laid out by rule. The case format refuses a card not wholly inside the bundle and
two cards sharing ground, and a label over nine letters, which would outgrow its card. The content loader holds every case to
the layout the page draws, at the phone's width and the desktop's, and refuses one where a thread runs through a card it
does not join or a knot, the button that cuts a thread, lands on one. Every case has positions and there is no automatic layout: a case
without them would be a case nobody had checked.

A burning spends the bed's herbs only when the shop supplies them: a case's `herbs_from` is `shop` (the default) or
`asker`, who brings the bundle, and only a `shop` case binds plants (`Case.binds`) that the burn takes from the shelf (#991, #1124).

It costs one of the shopkeeper's memories for each memory removed (story bible, Magic rules, "The worker pays"): one
per herb burnt, each the recipe made most often, ties to the latest, applied in turn ("What the workings cost, and why
each cost bites"). It takes the whole night and counts as one working on the water mark however many memories it burns.
The listing says the fewest memories the case can be done for, which the solver works out, and the commit preview names
every label the pencilled plan blanks, in order, from the function the command pays by. A burn needing more memories
than the recipes the shopkeeper has made is refused, and when even the fewest is too many the slip is greyed with the
reason before the bundle is opened (design rulings on #100, 2026-12-01). Since the price is one per herb burnt, every
herb that can burn must be one of the asker's memories (or, in a smoke, hold an effect): the case format refuses one that is neither, and one that is both. The solver holds a
guided First to the fewest memories the case allows.

A forgetting is not letting go, so it never writes a name on Ebba's list ("A name on Ebba's list is written once, and
the water mark moves"); the content checks refuse a list entry keyed on a forgetting's outcome.

The guided First is Lettice's, her fourth ask on day 41 (`lettice_forget`, an ask visit whose one pick owes the case
`lettice_brother`, due in ten days): three herbs, light the door, cut its thread to her boy, and the wedding, in moss,
stops the fire. It costs one memory, the first the shopkeeper spends (design ruling on #82), named on the step before
it is lit.

- **Rejected:** the prototype's spoilt bundles, a count of retries a smouldering plan used up. A plan that does not
  forget is refused at no cost, as a slack ring and an unreleased plan are.
- **Rejected:** a working per memory on the water mark. One night's forgetting is one working.

### The forgetting comes back later, with more herbs (owner, 2026-12-01)

Four more regulars ask to forget, each only once Lettice's brother was burnt and each a bundle with a wish, so the first
use of the case format's `wish`: its two outcomes are what the player cares about (the memory kept or lost), and the
burn's result names which. The reply's line is the same for both, so the verdict is answered by a scene on a later
played day, as the terms are. Each is a regular's ask visit: it can be declined, an echo says so on a later played day,
and no ending reads any of them. Herbs climb slowly toward the ceiling, one more at a time:

| Visit | Day | Herbs | Must go | Must stay | Would rather keep | Gate |
|---|---|---|---|---|---|---|
| Lettice (`lettice_forget`) | 41 | 3 | her brother | her boy's name, her wedding day | none, the guided First | |
| Wilf (`wilf_forget`) | 80 | 4 | Agnes on the causeway, her wet footprints | his eel trap | the first eel he sold you | Agnes walked home on day 75 |
| Ivy (`ivy_forget`) | 125 | 4 | the months he was kept, his last night | their wedding day | his face | her day-120 sign seen |
| Tom (`tom_forget`) | 176 | 5 | the day she said no, the May fair, the wedding coat | his work in the reed beds | the summer they were fifteen | Bryony's day-54 news that she called the wedding off seen |
| Hob (`hob_forget`) | 246 | 5 | Moss on the step, the day in the fen, Moss in the yard | his herd and his churn (one herb) | Moss as a pup | Moss called back |

Wilf is twelve, and a child's asking counts (story bible, Magic rules). Tom's lands on Everyone else is all right by
design: a kind, sad ask the player has to refuse, since a forgetting spoils that ending. He comes after either route
where Bryony tells him no herself, her answer to his cough on day 4 or to the second chance on day 46, and never after
she married him. His `when` reads her fate by the two entries her day-54 news writes, one per route
(`{"fate": "bryony", "is": ["list_bryony_tom", "list_bryony_tom_late"]}`), which holds once either is written. Gran's
release and letting the cottage go meet her fate too, but write other entries, so they never bring him. Hob is the
only holder of Moss's keeping, so the reply that forgets Moss also has him `lets_go` of it (story bible, Magic rules,
"It holds only while someone can't let go"): the burn concludes the visit, the ring leaves the wall and `State.released`
records it `"let_go"`, as it does for every holder who lets go, so the wall, the hold and a `when` on the ring all read
it. Each bundle is solved to a few winning plans, a handful of which keep the wish.

A herb's `memory` is plain text and neither a herb nor a pick has a `when`, so a bundle whose wish reads differently
on another path is a sibling case and a sibling visit, not a new field (design ruling on #1134). Wilf's wish is the first
eel he sold you only when the eels were traded; when they were left on day 1 he never sold the shop one, and his bundle
(`wilf_agnes_dare`) is a copy of `wilf_agnes` whose eel herb reads "the night on your step with the eel". The visit
that brings it (`wilf_forget_dare`) keys on `wilf_eels` being left, and `wilf_forget` keys on it traded, so exactly one
of them comes. A visit has no `variants`, so the pair steps aside by hand, and everything that read `wilf_forget` reads
the sibling too: the four thanks scenes, the three echoes, the grimoire's two entries and his four news lines each have
a `_dare` twin or condition. A test holds that the two cases are equal in every field but that one memory
(`app/tests/content/forget/test_wilf_dare.py`), which also holds each `_dare` scene, grimoire entry and news line equal to its
original but for the visit it reads. The grimoire's "He is twelve" is two entries, one per visit, because `shown` names a
single visit. The `leaves_the_eels` policy leaves the eels, so a run shows the sibling visit. The size plan (`app/gotobeds_app/content/data/workings/ceilings.json`) carries a row for the copy
at the original's size.

Losing the wish burns one herb more, so it costs one more memory, and a memory is a recipe the shop has made. No ask is
timed to wait for a recipe (design ruling on #248): each is due in an ordinary ten days or fewer, and the year having
too few recipes is the diagnosis ramp's to fix (#303). A plan the shop cannot pay for is greyed with its reason before
the bundle is opened, as for any forgetting, which is honest and no softlock.

What must hold is that every forgetting is payable before it lapses, by a player on no patron's route: its cheapest burn
is no more memories than the recipes offered by its due day (the ask's day plus `due_in_days`), those known by then that
make something and whose inputs the herb bed, a calendar event or an ungated trade visit offers, and from the first day
that many are offered an open day slot for the first make and an open night for the burn both fall on or before the due day
(`app/gotobeds_app/content/forgettings/afford.py`, checked at load; open is the calendar's closings that hold in every
ending). The chestnut bottle never counts, since its horse chestnuts come only as a patron's terms. The check assumes
Assessor level 0: a night the Assessor seals is work the player loses, as `deadlines.py` counts work missed in a seal.
A case that fails is a content defect, refused unless held in `afford_held.json` with the issue that fixes it, a list that
may only shrink and fails on a held case now in reach; it is empty. The check counts recipes offered, not made: what a
player holds is per run, and a plan that run cannot pay is greyed with its reason before the bundle opens. With the
recipes the shop ships, every forgetting is payable from its asking day, Tom's included; a year with too few recipes is
the diagnosis ramp's to fix (#303). The tests plant a restricted recipe set so the refusals still bite.
The simulator counts the same recipes (`recipes_offered`). For an outcome they cannot pay for (a lost wish, one
herb dearer), its branch run also takes Wat's horse chestnuts on his last visit before the ask and makes the chestnut
bottle before the burn (`app/gotobeds_app/sim/branches/memories.py`), so every outcome is steered. The diligent player takes
a forgetting only when the memories it already holds pay its cheapest burn, so it never lets one lapse.

- **Rejected:** a sleep tea offered beside Wilf's forgetting. An ask visit owes night work and nothing else
  (`ask_without_work`), and Wilf has no counter remedy to make his visit a diagnosis.
- **Rejected:** Tom's `when` on Bryony's fate itself. A visit may not wait on a fate, which can still come to be met, so
  the calendar could show him and be wrong; the day-54 scene reads the fate once both routes are settled.
- **Rejected:** a separate ring state for a forgotten keeping. One state, one representation: a holder who forgets is a
  holder who lets go.

## A working may win with a side effect

A keeping may have a second way to win: a ring that holds its goal and also holds another thing the asker loves (owner,
via the design session, on #776: "multiple solutions but some leave undesired effects that echo"). The burning is the
template. A bundle can forget the memory asked for and lose a loved one too ("her son goes too"), and the price shows it
before the fire is lit. The cottage's keeping is the one case today: the ring may hold Gran's latch as well as the
cottage. One case proves the shape, and a playtest says whether more are wanted.

- **Shown before the tie-off, always:** difficulty never comes from hidden information (docs/decisions/teaching.md,
  "Minigames teach by trying, not by text"). The board's status line names the side effect while the ring holds it
  ("The cottage held fast. The ring holds Gran's latch too.") and says the ring leaves it alone otherwise, and the
  price beside the tie-off becomes the side price.
- **It falls only on what the asker loves, or on the worker's price** (docs/story/magic-rules.md, rules 1 and 20). Never
  on a stranger, and never as harm to someone who wished harm.
- **It is never forced.** Every case keeps a clean winner, and the solver counts only the clean winners against
  `MAX_WIN_SHARE`. A side winner costs more, so it is no shortcut, and the share is never loosened to fit.
- **It costs a year more, paid once** (`SIDE_YEARS`). The side outcome is the result the visit records, and the years
  spent count it, so the year is derived, never stored. A side effect is not a second working, which would raise every
  later price, and a renewal costs the ordinary price. A releasing has no side effects.
- **It echoes once,** on a later played day: Bryony finds that the bolt on Gran's door won't go across.
- **An everyday form has no years** (design ruling on #969). The year above is for forms paid in years. A daylight side
  winner costs the same serve hour and no stock, and its only price is the consequence: the reply, which names the cause
  in the asker's voice, and one echo of its own. For a daylight form "no shortcut" means the worse winner gains the
  player nothing the clean one doesn't: no hour, no stock, no count. Fewer layers is fewer taps, not a gain. #968's loose
  knot is the precedent: a knot tied loose wins worse for the same hour, with its own reply and echoes.

The case names its side (`side`: the subject and its outcomes) beside its `holds`, as a forgetting names its `wish`. A
ring whose threading has a side effect is never released by a releasing case, because a cord is written once and the
ring may have been tied either way. Such a case would need a cord for each way it can be tied, each freeing every
subject it holds, so that nothing hangs half released.

An everyday bottle names its side the same way, `side: {subject, outcome}` (`app/gotobeds_app/minigames/bottle/parse.py`):
a bottle that catches the goal and that subject too, in the goal's mood, seals with the side's outcome
(`rules.with_side`). Josiah's stable names his old horse and Mrs Cobb's doorstep her linnet, each caught only by a bottle
that forgets the pins; the live line names the extra catch and the goal line still says "and nothing else". It is per
case, by the field, never global: Hob's dairy names none, so forgetting the pins there stays a miss with Hob's miss line,
and that is where the pins are taught. On the side route the bottle seems to work at first: the first break-week echo is
the clean one's (`echo_break_97a`, `echo_break_193a`), and the cost shows in the second (`echo_break_113c`, the horse off
his feed; `echo_break_209c`, the linnet gone quiet). Amos's smoke names the bog myrtle as its `wish` (the smoke paragraph
under "Every working has an everyday form at the counter"), and burning it gives him a headache (`echo_amos_smoke_head`).

- **Rejected:** a side effect on Gran's keeping. Her clock collides with lines that hear it strike, and a stopped clock
  means a death. Her geraniums are loved by Bryony only through Gran.
- **Rejected:** a side effect on undoing Gran's keeping. It would let the cottage's keeping go, and no run has both.
- **Rejected:** a new stored field for the extra year. The side outcome already on the save says it.
