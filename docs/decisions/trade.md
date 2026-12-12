# Decisions: trade and sourcing

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## Sourcing is an afternoon's commitment, paid in hours and in kind

The afternoon brings stock in without leaving the shop (the design doc's "Sourcing without leaving"; the story bible's
"Where your stock comes from"). Each way of doing it is a command that states its hours, what it brings and what it
takes before the player commits: tending Ebba's herb bed (any afternoon, common plants, nothing taken) or buying a lot from
Josiah's cart (only on the carter's days, paid with a bottled remedy or a plant for Coldhythe, since anything Mardle sends away
leaves on his cart). A content check keeps the two in step: what the calendar says the herb bed or the carter brings is
what sourcing can put in stock. The squeeze is the price and the hours: the shop's one bottle of stock pays either
Josiah's counter trade or the cart, and a sleep tea the cart takes may be the one Bryony is owed.

While work is open, a sourcing the player could do keeps an afternoon from passing on its own on a played day, or when
it comes with the carter. A wait for the cart lands where the cart can be used: it is refused, and so not offered, when
no carter sourcing would be accepted on its arrival afternoon (`no_sourcing_on_arrival`, the shop holds nothing he takes).
On a day the story does not
fill the herb bed stops the afternoon only while what it brings would let something owed be made, and with nothing open
only the cart stops (`docs/decisions/days.md, "Every played day is worth playing"`; "The cart holds its afternoon", below).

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
a player who sources once a day, from the herb bed or a lot on the cart that day (`not_sourced_in_time`;
`engine/supply/guarantee.py`). A lot counts only on a day its price is payable: one of its `wants` is a herb or a counter
remedy a player on no patron's route can hold by then, since a trade offered in goods nobody holds is not offered. Nothing is rolled and no lot is held back, so a miss is the player's: the simulator reads each
commission that lapses owing a remedy as "a source was offered in the window" or "none was offered", and the second is a
failure (`sim/guarantee/misses.py`). Which lot was bought today is saved state (`State.bought`, a lot's id and the day, added
at checkpoint FORMAT 8 with an empty `UPGRADES` step, since no live save holds one), so a second `Source` on a bought lot is
refused (`already_bought`), over the API as in the engine.

The lots are bought in the supplies sheet, where the player finds them cold. On a cart afternoon the slip says Josiah's cart
is in, and the Supplies button glows for as long as one lot is unbought. Each lot is a card laid out as the herb bed's ("Salt, one bag"; Brings, with its stock and what it is
used in; Costs one, the payments with the stock held; "Takes 1 h" in the footer) with its own Buy; the herb bed's card keeps "Do it". Both are
`bring_in`, whose label is the sourcing's authored `verb` (a lot's is "Buy"), so no second control shares its outcome.
Buy asks "What goes up to Coldhythe for it?" and lists each payment the shop holds, one choice each, nothing committed until
one is picked; closing the prompt loses nothing. The pick says what happened ("Josiah takes your sage and hands down the
salt.") and the card turns to "Bought today." with no Buy. A lot is bought once a day. On ending the slot with a lot
unbought, the End sheet asks first and says so, built by the server: with nothing bought "Josiah's cart goes on to
Coldhythe without your order."; with some bought, "Josiah's cart goes on to Coldhythe with the spirits." naming the unbought
good. With every lot bought there is no line. One line under the week
strip, at the panel's normal text size, names the lots: "Next cart, Friday: salt, spirits." or "Josiah's cart today: salt,
spirits.". A commission lacking an input a cart lot brings says where and when, in the existing shape: "Needs mustard seed
· Josiah's cart, Friday" for the soonest cart day on or before its due day (`LedgerView.cart_next`, from `lots.needs`). That line replaces the ingredient's own where-line on the wall note (the page leaves
the ingredient out of the generic lines, keyed on its id); the generic line stays where no dated line exists.
When a pool promise lapses, the End sheet's lapse says the last chance it had, under its own line: "Josiah's cart had mustard seed on
Friday." for the last cart day inside its window (`promise_days` back from its due day) that carried an input the shop
lacked (`LedgerView.cart_missed`, from `lots.missed`). Both days are fields from the rotation (`engine.cart_days`), the
words content lines with fills, never parsed.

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
day 1 or 2, with only those two carts and day 2's own in their eight days, still has every good. The hot salt bag is a green
visit's alone. Two promises owing one remedy at once is a squeeze the player settles with the move rule
(`docs/decisions/counter.md`, "A promised remedy is set aside, and collected"); the route floor fails a run that is
offered no move.

## Route plants are made at the counter

Coltsfoot tea (a dry cough, green) and willow-bark tea (rheumatism, and the ague's willow answer) are made from what
Bryony's routes bring, so a pool visit whose real problem they meet owes them as made, whatever the season (design
session, #828). Yarrow, horehound, peppermint and elder rob stay on Ebba's shelf: a rob is the syrup boiled down in autumn
and kept through winter, and the others are the winter medicines the bible gives from the shelf. A remedy has one
nature across the pool, made or shelf (`two_natures`, `app/gotobeds_app/content/customers/checks.py`).

The draw brings a visit owing a route-plant remedy only on a day its finish is guaranteed within `promise_days`
(`unfinished_on`, `app/gotobeds_app/engine/counter/draw/unfinished.py`); cart goods keep the content check above. A pool
entry owing such a remedy that the draw brings on no played day of a season it is listed for is refused
(`never_drawable`, `app/gotobeds_app/content/supply_checks.py`): such a twin is cut, not retargeted, since a coltsfoot
cough out of season is simply not a visitor.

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
trade visits included, so it never earns a played day on its own; the calendar shows a gated trade visitor's goods only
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
the kind a patron was last paid in, through a `when` on `terms`. Only scenes wait on terms, as on trust.

Every patron night job offers terms, not only each patron's first: asked once and then gone, terms would be a mechanic
introduced and dropped (design ruling on #96, follow-up). A choice nothing reacts to doesn't ship, so every kind of term
a job offers is answered by a scene at that patron's next visit, keyed on the kind. After the patron's first terms job,
the scene also keys on that job's own result: when the job lapses, the last terms paid are an earlier job's, and the
line would answer the wrong job. A patron's last job, with no visit of theirs after it (Abner's day-276 releasing), is
answered by the endings, which read `State.terms` through the same `when`. The loader checks that every term has one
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

- **Rejected:** keying the line on the salve's id. A second such remedy would read differently from the first.

## Bryony walks the route you pick

From Candlemas nettles to Michaelmas sloes Bryony picks for the shop, and on a picking Wednesday the player chooses which of Ebba's routes she walks (design session, #828). Each Wednesday from day 80 to day 234 is a played day of the calendar event `picking`, with no customers, and each route is a sourcing of that event: the same shape as a cart lot, and the afternoon is held the same way (`event_hold`). From day 241 those Wednesdays are ordinary days and the afternoon is the herb bed.

A route's `windows` give each plant a from and a to date; a route brings only the plants in season on the day it is taken, and a route with none in season does not come, so it is never offered (`brings_on` and `comes_in`, `app/gotobeds_app/engine/supply/comes.py`). The plants only routes bring are route-only ingredients, so the pool remedies that win with them are owed as made, and the ingredient guarantee counts a route as the day's one sourcing beside the herb bed and the cart (`guarantee.py`). A made remedy whose input only a route brings cannot be owed after Michaelmas: the guarantee decides, with no hand list.

Three routes, named for places the village already has, bring two wild plants that come from nowhere else (coltsfoot and willow bark), and sundew, which Bryony's own ask also brings. Each plant is on a route only in the months it is real for an East Anglian fen, one of each a walk (`app/gotobeds_app/content/data/sourcing.json`, `windows`; `app/tests/supply_contract/test_route_only.py` holds the months, the one supply, and each route's windows). **Holt and churchyard**: willow bark from 15 April to 9 September (it runs into harvest, the bark being separable all summer). **Drove and wash pasture**: coltsfoot 1 May to 10 July. **Lode bank and third post**: sundew June to August. A picking Wednesday on which no route brings anything is an ordinary day, with no "Picking" in the strip and no prompt (`picking_days`, `app/gotobeds_app/engine/supply/comes.py`, applied as the content is loaded): the last walk is Wednesday 9 September (day 220). The herb bed brings none of them.

Once Bryony has asked for a keeping her walks stop (`app/gotobeds_app/content/data/counter/picking.json`, `closed`): no route comes and the afternoon is the herb bed. While she is wary the walk still happens: the basket is left on the step and she takes the route from a slip (`wary`), with one line of narration for that morning. Both are `when`s on state, never on text. Rain changes only the flavour of a walk, never the basket. The week strip reads the same closure (`picking_closed`, which the engine's `walks_closed` uses): once the walks have stopped no day of the strip says Picking. On a picking afternoon the Supplies sheet lists the offered routes first, then the herb bed.

The page draws the choice on the supplies sheet's own cards: each route offered is a card naming today's `brings_on` goods (`app/gotobeds_app/api/views/sourcing.py`, `route`), and the slip's prompt and the line for a route picked, wary or not, come from the server (`app/gotobeds_app/api/views/routes/picking.py`; `route_prompt` on the state), so the client words none of them. The prompt is shown only while a route can still be picked.

The tie keeps the supply calendar's promise: a walk already shown certain still happens (`docs/decisions/principles.md`, "Every shown number comes true"). Content is checked so that no picking day falls from the day a beat that asks the keeping is placed through `CERTAIN_DAYS` after it (`walk_shown`, `source_checks.py`), so the closure can read the state at once and still never cut a shown walk. Day 73 is therefore not a picking day: the ask on day 72 is answered the day before. The first picking Wednesday after the tie shows one closing line once, in Bryony's own words: "I can't walk Ebba's routes any more. You know why." (`picking_tied`, a closing vignette in `app/gotobeds_app/content/data/front/idle.json` whose `when` is her asking and the picking day); after that the afternoon is the herb bed and the strip shows no "Picking".

- **Rejected:** routes that bring only what existing recipes use. That is the herb bed with extra steps, and a Wednesday with no customers makes it a choice with nothing in it.
- **Rejected:** one sourcing per window segment. Editing a window would change ids that saved commands name.
