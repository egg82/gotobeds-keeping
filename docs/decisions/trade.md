# Decisions: trade and sourcing

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## Sourcing is an afternoon's commitment, paid in hours and in kind

The afternoon brings stock in without leaving the shop (the design doc's "Sourcing without leaving"; the story bible's
"Where your stock comes from"). Each way of doing it is a command that states its hours, what it brings and what it
takes before the player commits: tending Ebba's herb bed (any afternoon, once a week, common plants, nothing taken) or buying a lot from
Josiah's cart (only on the carter's days, paid with a bottled remedy or a plant for Coldhythe, since anything Mardle sends away
leaves on his cart). A content check keeps the two in step: what the calendar says the herb bed or the carter brings is
what sourcing can put in stock. The squeeze is the price and the hours. In the first week, one lump of camphor comes
before two promises of camphor ointment fall due (`docs/decisions/counter.md`, "A promised remedy is set aside, and
collected": the squeeze is shown, never refused). And a sleep tea the cart takes may be the one Bryony is owed. The herb
bed is one of the careful player's tools for helping most people most of the time; it never gets the player out of
every squeeze (owner, 2026-12-13).

While work is open, a sourcing the player could do keeps an afternoon from passing on its own on a played day, or when
it comes with the carter. A wait for the cart lands where the cart can be used: it is refused, and so not offered, when
no carter sourcing would be accepted on its arrival afternoon (`no_sourcing_on_arrival`, the shop holds nothing he takes).
On a day the story does not
fill the herb bed stops the afternoon only while what it brings would let something owed be made, and with nothing open
only the cart stops (`docs/decisions/days.md, "Every played day is worth playing"`; "The cart holds its afternoon", below).
The work that counts as owed is a remedy a commission is owed and the plants an owed forgetting's bundle binds
(`engine/supply/needs.py`, `owed_inputs`; `feeds_owed` in `engine/supply/source.py`), so an afternoon stays open for the
bed while a burning is short of a plant it can bring (#991).

A cart lot bought with no payment named never takes what an open promise needs (`held_for_promise`, `engine/supply/source.py`,
`price`): the engine does not break a promise for the player. What is held for a promise is a herb a promised remedy's
recipe or an owed forgetting's bundle uses, while the shop holds no more of it than they need between them, and a made
remedy a commission is owed with none set aside (`engine/supply/needs.py`, `held_for`). When every want the shop holds is
held, the lot is refused and keeps its Buy, which opens the pay picker, where the player may still name the held thing as the
payment. The picker says whose it is before the commit, from the view's `held_for` fields (`HeldForView`:
`work` is `forgetting`, `remedy` or `waiting`): "Lettice's forgetting needs it.", "Nan's chest linctus needs it.",
"Nan Teale is waiting on it."; on the card that can take nothing, the same with the item's name.
A Make that would spend a herb an open promise holds is the player's choice too, seen before the commit and not blocked (#1128): the
mortar's card says "Lettice's forgetting needs the sage." under its Uses line, from the recipe view's `held_for` (the same
`HeldForView`, leaving out the promise the recipe's own remedy is owed to) and the same words. Over the shipped play a Make was
what took a herb an open promise held 244 times, a named payment never (the sim player reads the pay label and skips a held want) and the default payment never (630 sim runs, #1128); no Make lapsed a promise.

## The cart's lots turn in a fixed order

The cart's one order is two lots of one: a bag of salt (`carter_order`, the id it always had) and a bottle of spirits
(`cart_spirits`), each paid with one remedy or one herb-bed plant, the player's pick of its `wants` (`Source.pays`). Which
lots the cart brings on a day is a rotation in `app/gotobeds_app/content/data/counter/lots.json` (a load per cart day, the nth cart day since day 1 taking
load n mod the season's list), worked out from the calendar, never rolled (`engine/supply/lots.py`). Every
season is one cycle of three loads: ginger, mustard seed and camphor; goose fat, pearl barley and cloves; salt, spirits and ginger
again. The cycle starts on the first cart day after day 2: a cart day marked `event_hold: false` brings the load
`lots.json` names as `unheld` (salt and spirits, as day 2's cart shipped) and does not count in the rotation. The calendar's
arrivals list only the day's lot goods. The lots are paid in herb-bed plants as well as remedies, so one tending (2 hours)
pays for two lots (sage and bog myrtle), and the size of a lot is the lever, not a count shown on the slip.

The guarantee is a content check that fails: every made-remedy promise, from every day it can open, has its inputs
reachable within its `promise_days`, and every input a standing want needs is reachable within the week from its scene, by
a player who buys a lot on the cart once a day and tends the herb bed once a week (`not_sourced_in_time`;
`engine/supply/guarantee.py`). The floor reads from the moment a promise is accepted: no herb promise is unkeepable from
then. The bed's week counts from the week the promise is accepted in, since its plants are either still in the bed or in
hand from that week's tending; spending them on a cart lot after is the player's choice, and nothing is refused at the
counter for it (`content/forgettings/bound.py` holds each burning to the same reading). A lot counts only on a day its price is payable: one of its `wants` is a herb or a counter
remedy a player on no patron's route can hold by then, since a trade offered in goods nobody holds is not offered. Nothing is rolled and no lot is held back, so a miss is the player's: the simulator reads each
commission that lapses owing a remedy as "a source was offered in the window" or "none was offered", and the second is a
failure (`sim/guarantee/misses.py`). Which lot was bought today is saved state (`State.bought`, a lot's id and the day, added
at checkpoint FORMAT 8 with an empty `UPGRADES` step, since no live save holds one), so a second `Source` on a bought lot is
refused (`already_bought`), over the API as in the engine.

The lots are bought in the supplies sheet, where the player finds them cold. On a cart afternoon the slip says Josiah's cart
is in, and the Supplies button glows for as long as one lot is unbought. Each lot is a card laid out as the herb bed's ("Salt, one bag"; Brings, with its stock and what it is
used in; Costs one, the payments with the stock held; "Takes 1 h" in the footer) with its own Buy; the herb bed's card keeps "Do it". Both are
`bring_in`, whose label is the sourcing's authored `verb` (a lot's is "Buy"), so no second control shares its outcome.
Buy asks "What goes up to Coldhythe for it?", says that any one of them buys it when the shop holds more than one, and lists each payment the shop holds, one
choice each with what it is used in (or Ebba's label for a remedy), nothing committed until one is picked; closing the prompt loses nothing. The pick says what happened ("Josiah takes your sage and hands down the
salt.") and the card turns to "Bought today." with no Buy. A lot is bought once a day. On ending the slot with a lot
unbought, the End sheet asks first and says so, built by the server and naming every good still unbought, in the order the cart offers them, joined plainly: "Josiah's cart
goes on to Coldhythe with the salt and spirits." with nothing bought, "...with the spirits." with the salt bought, and for three
"...with the cloves, pearl barley and goose fat." (never "without your order": the player may never have placed one). With every lot bought there is no line. One line under the week
strip, at the panel's normal text size, names the lots: "Next cart, Friday: salt, spirits." or "Josiah's cart today: salt,
spirits.". A commission lacking an input a cart lot brings says where and when, in the existing shape: "Needs mustard seed
· Josiah's cart, Friday" for the soonest cart day on or before its due day (`LedgerView.cart_next`, from `lots.needs`). That line replaces the ingredient's own where-line on the wall note (the page leaves
the ingredient out of the generic lines, keyed on its id); the generic line stays where no dated line exists. When the
soonest cart is today's, the line says "Needs mustard seed · Josiah's cart, this afternoon" (`lots.needs_today`), never the
day's date. When that is the only cart left that brings the input before the promise falls due, today's or a later one, the
line ends "· No other cart brings it before this falls due." (`lots.last`, `CartDayView.last`). On the cart afternoon, ending
the slot with that lot unbought adds, under the line that the cart goes on, one line for each such promise in ledger order:
"No other cart brings camphor before Ivy's camphor ointment is due." (`lots.unbought_last`, `EndSlotPreviewView.cart_last`).
A recipe holds at most one input whose first source is the cart, because the note carries one cart line (`two_cart_first`,
`source_checks.py`). The make sheet reads the same line for the promise chosen (`docs/decisions/counter.md, "A promised remedy is set aside, and collected"`).
When a pool promise lapses, the End sheet's lapse says the last chance it had, under its own line: "Josiah's cart had mustard seed on
Friday." for the last cart day inside its window (`promise_days` back from its due day) that carried an input the shop
lacked (`LedgerView.cart_missed`, from `lots.missed`). When that day's lot was bought and a later make set aside for
another promise takes the input (`State.made_for`, written by each `make` with `aside`; a save from before FORMAT 9 holds
none), the line says where it went: "Josiah's cart had camphor on Tuesday 10 March, and the camphor went into Wilf's ointment."
(`lots.missed_into`; the good is named again because ingredients carry no number to agree a pronoun with; the remedy goes by its `noun` where a name is long and its last word would do alone, the lower-cased name otherwise: `noun` is kept only on camphor ointment, mustard plaster and goose-fat rub; design ruling on #965). Once no cart is left to bring an input before the promise falls
due, its note says "No cart brings camphor before this falls due." in place of the cart's days, for an input whose first
source is the cart (`LedgerView.no_cart`, from `lots.none_left`). A lot bought today is no longer on the cart for either
line, nor for the dated line. The days are fields from the rotation (`engine.cart_days`), the
words content lines with fills, never parsed.

## The herb shelf holds a few of each plant

Each of the herb bed's plants is capped on the shelf (`"cap": 3` on the `herb_bed` sourcing, `engine/supply/cap.py`),
so tending with every spare hour cannot pile up herb fodder that pays the cart's lots for free and steps around the
squeezes above. A tending brings each plant only up to the cap less what is held of it; what one plant holds never
takes room from another. A plant already over the cap gets nothing from the bed and loses nothing. The squeeze counts
the bed's coming herbs through the same cap, day by day (`engine/supply/squeeze.py`), so a plant at its cap whose bed
brings no more shows the squeeze the player will meet.

The bed yields by the week, Monday to Sunday (`engine/supply/bed.py`): a week grows each plant's `brings` (three, the
cap), a tending picks what has grown, and a second tending in the same week is refused `already_bought`. A week not
tended waits in the bed, each plant up to the cap; it never lapses. A tending is recorded with the cart's lots and may
share a day with one. Skipping a week is the player's to choose. The bed always gets the
player out of a herb held for a promise, because the hold comes 7-10 days before its due day and so spans a Monday. The
squeezes it can't fix are two promises wanting one cart good, and the hours. Those are what the squeeze mark counts
(owner, 2026-12-18): a let-go, a lapse or an ask declined for a shortage tending the bed could not prevent. The mark holds
when the careful player meets one after week 1 in most seeds (#1156).

The bed's card says where the week stands, from the served `tended_this_week`: "The bed grows once a week, on Monday.", or, once it is
picked, "You picked the bed this week. It grows again on Monday.", with nothing listed as brought. A shortage line that names the bed
as a source follows the same field, carried on each herb-bed source of a need: "Needs sage · Ebba's herb bed, afternoons"
while the week's growth waits, "Needs sage · Ebba's herb bed, from Monday" once it is picked (#1158), so the line never
sends the player to a bed that would refuse them.

The cap is per plant by design ruling on #991, replacing a total of 8 across the bed's plants (#1115). The
total let plants the player never used fill the shelf, so a burning that binds three bog myrtle was refused for want of
room the unused angelica and comfrey held; ranking the room by what is held least could not fix that, since nothing
outranks a plant the player is not using. The cap is at least the most any one working, recipe or burning binds of a
single plant (Tom's three bog myrtle), and a load-time check holds every binding to it
(`check_capped`, `content/source_checks.py`). K = 3 is that floor, the largest single binding, and it is the rule: the
cap limits what the bed brings, not what trades take. A measure over 630 played runs (480 policy runs, 150 sweep runs)
kept the median pile of each plant within K + 1 under K = 3; an uncapped bed piled valerian, comfrey and angelica past
twenty in the 90th percentile.

What the shop spends the bed's plants on: a remedy's inputs, a smoke's and a burning's binds (#991). A memory forgetting spends
one dry sage and the bog myrtle its bundle binds (#1128), so sage is no longer the bed's unused plant; the most one burning
binds of a single plant is still Tom's three bog myrtle.

The card says what the cap cut: each plant `count` is what comes in now and `clipped` how many stay in the bed
(`BringView`), with `cap` on the card (`SourcingView`), and the page adds "The shelf holds 3 sage at most, so 1 isn't
picked." for each plant cut ("so 2 aren't picked." for more than one) and "Not picked" under a plant that does not come.
A cut plant is not kept for a later tending: each tending is clipped afresh. The offer's `brings` is the cut
one, and the simulator holds the engine to it (`source_shown`). The finish check at serve cuts the bed the same way
(`engine/supply/finish.py`), so a promise whose plant cannot come in time is not shown as keepable. A binding past the
cap is never sourceable: the load-time sourcing check (`engine/supply/guarantee.py`, `unsourced`, which the burnings'
check in `content/forgettings/bound.py` reads) refuses it whatever its window, and the simulator's acceptance fork
stops searching a commission that binds more than the shop can hold (`sim/guarantee/prune.py`), its cause naming the
cap (`cap.past_cap`).

## A made remedy is promised, then called back for

An ordinary customer whose real problem is met by a remedy that has to be made up is owed it, as a regular is, but no
commission is written for them: the pool's `promise_days` (`app/gotobeds_app/content/data/counter/customers.json`, 8) is how long the promise runs, read by
`due_of` when the serve owes, since a pool visit carries no `due_in_days` of its own (one would put a customer the player lets
go on the ledger). Serving the case says "You have no warm ginger made up. Hob will come back for it by Friday 13 March.",
the remedy and the due day's date filled from the ledger as the wall note's. Setting the remedy aside sends the customer's
call-back scene the next front-room slot (`call_back`, one scene per owing visit, built as the content is read, repeatable
since two villagers may call back on one day): "Hob comes back for the warm ginger you set aside." The ledger is empty once it
is handed over, and a promise with nothing set aside lapses on its due day as any does.

Eight days, because the cart brings three lots a day and the six goods (ginger, mustard seed, camphor, goose fat, pearl barley
and cloves) share the cycle with salt and spirits: an eight-day window always holds three cart days, which is three loads
(four days held two, and six goods did not fit). That is a content check, not a hope: every pool visit that owes a remedy, from every
day it can come, must have the remedy's goods offered and sourceable a day at a time inside `promise_days` of that day
(`_pool_promises`, `content/supply_checks.py`); the six goods fill the first two loads of the cycle so a customer who comes on
day 1 or 2, with only those two carts and day 2's own in their eight days, still has every good. The hot salt bag is owed
only for Josiah's tooth wind, in thaw and green, and only on a carter day. Two promises owing one remedy at once is a squeeze the player settles with the move rule
(`docs/decisions/counter.md`, "A promised remedy is set aside, and collected"); the route floor fails a run that is
offered no move.

## Letting someone go is expected

Letting someone go is expected. A keeper who takes on more than the week holds will have to let someone go with their complaint, and the game treats that as a choice, not a failure: the one let go is disappointed and says so, and nothing else is taken from you.

For an ordinary customer the let-it-go sheet says that and no more (the view's `ordinary_customer` field, never the customer's name or the sheet's words, picks it): "Let Amos go without it?" and "Amos will have to do without it. That's the only cost." `promise_broken` is set only for a patron, whose trust a broken promise costs; a pool customer moves no trust, so the sheet warns of none.

## Pool remedies come from Ebba's shelf, not the routes

No pool remedy is made from a plant Bryony would pick on a walk: the remedies the pool's customers are given from the
shelf are on Ebba's shelf in every season, since herbs are dried and kept and the shelf is that stock (the owner's
choice, #828). A remedy has one nature across the pool, made or from the shelf, since the case foot says which
(`two_natures`, `app/gotobeds_app/content/customers/checks.py`), and a pool entry that can owe a made remedy but that the
draw brings on no played day of a season it is listed for is refused (`never_drawable`,
`app/gotobeds_app/content/supply_checks.py`).

- **Rejected:** Wednesday picking routes (#828, built on a branch and not merged): on a picking Wednesday the player
  would choose which of Ebba's routes Bryony walks, each bringing the wild plants in season. Dried herbs keep, and Ebba's
  shelf is that stock, so no pool remedy needs a fresh plant. Of everything the shop's work needs, the herb bed lacks only
  sundew, and Bryony already brings that when asked. A weekly stop with no decision in it is a chore (owner, 2026-12-12).
- **Rejected:** making the pool's coltsfoot and willow-bark teas from what the routes bring. It held those customers off
  the days the plant was out of season, and cut the visits that then could never come.

## The cart holds its afternoon

Every day the carter comes is played, so the afternoon on one is never passed on its own: while an order from the cart can be
accepted now the afternoon waits for the player to order or to end it, with the ledger empty as much as with work open. A cart the player cannot pay never holds it, since an empty slot is
never offered. Day 2 is the one carter day that does not hold: its own trade stands in for the cart (`event_hold:
false` on that day in `days.json`). The key is the sourcing's `supply.kind` and the played day's field, never the
weekday (`app/gotobeds_app/engine/supply/source.py`, `stops`).

The forager is Bryony (owner, 2026-12-01). While one of her visits is at the counter, in whatever slot, the player can
ask her for a named plant from Ebba's routes: a sourcing of its own, stating its hours and its price in kind (a remedy
she needs, a sleep tea), paid when asked. She brings it two days later: the calendar shows her basket on that day, and
the plant is in stock from that day's dawn. A content check keeps the delay within the days the calendar shows for
certain, so the date shown always comes true. A visit of hers placed so that she can be asked may carry a `when`,
trade visits included, so it never earns a played day on its own; a scene of hers marked `stops_by`, a call with nothing
to trade, can be asked and is listed on the calendar the same way; the calendar shows a gated trade visitor's goods only
on a save the `when` holds for, decided before the day is certain as any `when` is, and never counts them toward the
ingredient guarantee. She forages whatever her trust, as the bible says, so the asking does not
key on a band. The price and the two days are placeholders, tuned with the other costs.

A patron's favour is not a verb of its own: patrons pay for commissions in rarities, so a rarity is a commission's
reward, authored on the reply it comes with (`pays`) and put in stock as the visit concludes. A reward is never shown
before the work: replies differ by outcome, and outcomes name the answer.

- **Rejected:** a delivery queue for the cart (order now, arrive on the next cart day). More state, and no decision it
  adds. The forager's two days are the exception the owner ruled for: asking ahead is the decision.
- **Rejected:** a delivery beat for the forager's basket, so a wary Bryony could leave it on the step. A basket
  arrives at dawn, often on a day that passes unplayed, and a beat of its own would earn no played day; her basket on
  the step is a scene on her band instead (`docs/decisions/trust.md, "Per-patron trust, no global meter"`).

## Trade is in kind; there is no coin

Nothing counts money. Regulars trade in kind (Hob's butter, Wilf's eels) and patrons pay in rarities or secrets, as
the story bible has it (owner, 2026-11-30).

Superseded 2026-12-01: this section listed favours beside rarities and secrets; the design ruling on #96 cut them.

- **Rejected:** a coin purse. It would be a second currency with no job the trades don't already do, and money is
  never the threat (the design doc cut bills).

## A standing arrangement settles on Go on

A trade nobody weighs is not a choice. Josiah's day-2 cart visit carries `settles` (a field on the trade visit, never
read from words): he arrives, his lines are read, and on "Go on" the salt comes in and the Coldhythe bottles go to his
cart, at no hours. No game reaches his day-2 morning without the starting bottles (nothing on day 1 consumes bottled
stock: no recipe takes it, no reply hands it over, no day-1 trade or sourcing wants it, and a search of every command
sequence through day 1 found none that does), so the visit has no `left` exit and the content check does not ask for one
on a settling visit. Were the stock ever gone the engine still brings the salt and records `left`. The `trade` command
is still accepted on such a visit, so a saved log that took the trade replays to the same stock and results.

- **Rejected:** moving the stock through a scene's `wants`. Scenes have no trade result to record and a saved log's
  `trade {visit: josiah_cart}` would be refused on replay, changing a tester's game under her.

## Patrons pay on terms

Setting a price is a short story choice, never haggling (design doc, "Trade: terms, not haggling"): when night work
is promised, a keeping or a releasing, the patron is asked what they will pay. The answers are a rarity, a secret, or
nothing, and what the player asks for says who they are becoming. The patron stays at the counter while the terms are
asked. "Nothing" is a choice of its own, and letting the patron go, or ending the slot, without choosing asks nothing.
The terms are paid when the work is done. A job that lapses pays nothing (design ruling on #96, 2026-12-01).

A rarity goes into stock, and a recipe the shop knows must use it: an ingredient nothing uses would be a payment that
lies. A secret is a fact about the village or the marsh, never the patron's own secret. It has to help in play, so it is
a grimoire entry keyed on being paid (`{"paid": term}`), and an entry about an ingredient teaches that ingredient's tags
without it being used up. It is offered only while its entry is unwritten ("Every option works as worded, and none is
offered twice"). Terms are authored on the reply that promises the work. Unlike `pays`, they show before the work,
because the diagnosis is already committed and they cannot give the answer away.

A price is one card of figures, a row for each kind offered, each row opening with its choice's words, wherever it is asked.
It sits by the choices it is read for: under the note's picks when nobody is at the counter (work promised from a wait or at
night), under the patron's picks at the counter on a phone, and on the counter top by the ledger's edge on a desk screen
(`docs/decisions/presentation.md`, "Real art only"). All are drawn by one component from the same fields
(`docs/decisions/principles.md`, "One action, one word, one place").

Terms move no trust. Each job's term is recorded on the save (`State.terms`) for the endings, and a scene may key on
the kind a patron was last paid in, through a `when` on `terms`. A line about one particular job names that job as the
`when`'s `job` and reads what that job was paid in, whatever the patron paid later (#1050). Only scenes wait on terms, as
on trust.

Every patron night job offers terms, not only each patron's first: asked once and then gone, terms would be a mechanic
introduced and dropped (design ruling on #96, follow-up). A choice nothing reacts to doesn't ship, so every kind of term
a job offers is answered by a scene at that patron's next visit, keyed on the kind. After the patron's first terms job,
the scene also keys on that job's own result: when the job lapses, the last terms paid are an earlier job's, and the
line would answer the wrong job. A patron's last job, with no visit of theirs after it (Abner's day-276 releasing), is
answered by the endings, which read `State.terms` through the same `when`. A scene that names the job (`job`) answers it
wherever it is placed after the job settles. The loader checks that every term has one
of these readers (`app/gotobeds_app/content/terms/readers.py`).

Which patron offers what is content, from the rulings: Bryony a sundew or nothing (her routes are the May fair's
offer), Wat a rarity from his horse-dealing, a secret, or nothing, Abner every kind, apologising whatever is asked, and
Lettice, for her forgetting, two bottles of spirits from her cellar, a secret (an innkeeper hears everything), or
nothing (ruling on #101). Spirits are cart stock, not rare, so her card says what they are and never calls them a
rarity (ruling on #188); suppers alone would be a favour, which the ruling on #96 cut. A patron offers the same terms on every job, so a secret already paid
is not offered again. Regulars trade in kind and offer no terms. Wat's last visit (`wat_kit_cough`) is counter work,
and Kit's ring at Michaelmas is renewed from the wall with no commission, so neither asks terms.

- **Rejected:** favours (design ruling on #96). A favour that is only recorded does nothing the player can see, and the
  #75 ruling had already folded patrons' favours into rarities.
- **Rejected:** coin (owner on #84, "Trade is in kind; there is no coin").
- **Rejected:** terms moving trust. The trust economy and how endings are reached stay as they are. Trust may move
  terms, though: a term can be offered only in some bands (`docs/decisions/trust.md, "Per-patron trust, no global meter"`).

## A remedy that cannot be made again says so

A counter remedy that no recipe makes and that no trade offer, payment, rarity or sourcing brings into stock is
one the shop will never hold more of than it opened with. The shelf and the trade card that gives it up say so, under the
stock line: "You can't make more of this. Once it's gone, it's gone." (design session, #891). The server decides it
from the content (`no_more`: nothing in the content brings the remedy in), never from an id or from the remedy's
`on_hand`, so any remedy in that state reads the same way and one that can be restocked some other way never does.
Today only the salve for reed cuts qualifies: Wilf's day-1 trade, Bryony's reed cuts and her fen edge each want the one pot.

Under that line, the card and the shelf draw Ebba's note about the remedy, quoted as hers (`Ebba's note: “…”`), so the
planning hint stands at the moment of choice (design ruling on #971, after playtest 6: a tester traded the one salve to
Wilf on day one, and Bryony's note, which sat only in the book, had named her cuts as "bramble" and promised a basket
the game does not have). The note is the lines of the account book page whose `remedy` field names the remedy
(`book.json`, checked against the remedies at load); it is drawn only while the remedy is `no_more`, never matched on
text, and any later such remedy whose page carries the field gets the same row. It states a known fact and predicts
nothing: the squeeze (one pot, three trades that want it) stays, and there is no gift or basket.

- **Rejected:** keying the line on the salve's id. A second such remedy would read differently from the first.
- **Rejected:** a gift or basket for the note to promise (favours were rejected on #96).
