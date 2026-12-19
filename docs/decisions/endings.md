# Decisions: endings

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## The patron who trusts you most picks the ending

The ending is decided on day 284, the day after Martinmas (`app/gotobeds_app/engine/endings/`). The bible does not say
what ends the year. Martinmas is the last day any patron's work can be done (Abner's last visit is due by it, so its
work can still be done that night), so the next morning is the first on which nothing can change the rule's inputs
(design call on #104). Before that day no ending is reached, unless the shopkeeper walks into the marsh. The rule,
first that applies, so The shop beats Everyone else is all right, which beats Spread thin (story bible, Story tab,
"Endings"; design rulings on #104 and #217):

1. **Into the marsh**: from the dawn after the night of the working that brought the years spent to 45, whatever the
   day and whatever any patron's trust ("no patron's trust stops the work taking you"). It can only come before the
   ending day, since no working is done after it.
2. **The shop**: the back room was never opened, so the save has no working.
3. **Everyone else is all right**: no keeping, calling back or forgetting, and each patron's fate met (ruling on #270:
   not every real problem, since each of thirteen visits was then a single point of failure). **A fate is the patron
   letting go, which is exactly their name written on Ebba's list** (design ruling on #270 and #287, 2026-12-01, which
   replaced "the fate the scene shows"): any of that patron's letting-go entries meets it ("A name on Ebba's list is
   written once, and the water mark moves"), so the ending, whose last scene writes the shopkeeper's line once all four
   names are written, always ends with it. The bible defines the ending as "for once nobody in Mardle is holding on too
   hard, you included". Each `fates` entry on the ending's row names a patron and, in `not_by`, any of their entries that
   writes the name for every other reader without meeting this ending; the row copies no visit, since each entry's
   `learned` is what can meet it. Wat's fate is Kit released and growing (`kit_grows`) only (amendment, 2026-12-01): the
   bible's scene is "Kit has new boots and has been asked what he wants", and an ending warm for everyone else cannot
   have Kit dead, so the easy end is his `not_by`. Being asked is not letting go: `wat_told`, `wat_kit_supper` and the
   angelica draught are steps toward a fate and meet none. A renewal counts as a keeping: it keeps someone held, so it rules
   this ending out. The absolute rules are unchanged. One reading answers it
   (`app/gotobeds_app/engine/endings/fixed.py`): the ending rule, the reach bound, the simulator's steering, the route floor and the
   content checks all go through it, and a scene keys on a fate with a `when` on `fate` naming the entries it reads
   (`{"fate": "abner", "is": ["list_abner_water"]}`), which holds once one of them is written; `"unmet"` holds while
   none is. A test refuses two scenes with the same lines that differ only in which of a fate's entries they read.
   Bryony's Spread thin wedding called off and Tom's forgetting read her fate by the two entries her day-54 news writes,
   so they mean "she told Tom no herself" and never Gran's release. The day-54 news is two scenes, one per visit that
   tells her (`bryony_called_it_off`, `bryony_called_it_off_late`), since each writes its own entry. A marriage is told on
   day 54 by a scene per route (`bryony_married_settled`, `bryony_married_declined`, `bryony_married_none`) that writes no
   entry, so no ending reads it; a run plays at most one of them and `bryony_called_it_off`. Kit's and Maud's
   clauses in the other endings read whether their keeping was released.
4. **Spread thin**: no way is finished. Bryony's page has a piece written on day 7 in every game, so the bible's
   "started ways" asks nothing more.
5. Otherwise the top patron is the most trusted of those whose way is finished (ties to the way finished first, then
   content order), and the second the most trusted of the others (ties to content order). The pair's mix plays when
   both trust the shopkeeper (above 0), the second at least three-quarters as much as the top, and the ways the mix's
   row requires stand so: The broker and Led home need both ways finished; Boots that fit needs Wat's finished and
   Bryony's not, since in it the nine nights never happened (design ruling on #104), and Kit still kept when Wat's arc
   ends, since in it Bryony takes over his keeping (ruling on #258). That last is the row's `when`, a list of conditions
   on beats' results read as any `when` reads them (`wat_kit_grow` and `wat_kit_cough` left where Kit is still nine), and
   on where a ring stands (`{"ring": "kit", "is": ["hung"]}`): Bryony can only take over a keeping that is still tied, so
   a Kit whose ring gave way is in Honest prices, not here.
   Otherwise the top patron's ending plays with the second at the door. Because The broker and Led home need both ways, a player must be able to finish
   both in one run inside the trust rule: at least two distinct schedules for each, played by the steered simulator
   player from a new game, finish both ways and reach the mix (`app/tests/ending_contract/mixes/test_mix_schedules.py`). If a
   content change leaves fewer, the content changes (a deadline, a night, the order of beats, a recovery visit), never
   the rule (owner ruling on #104 and #111). The rule covers every ending, so Boots that fit has two such schedules too.

**The ending is fixed once reached.** The dawn that reaches it (the ending day's, or the walk's) writes it on
`State.ending` (`fix`, run at every dawn after what it finds past due, and after every command beside the grimoire's),
so the rest of that day is played with it fixed, and from then on the ending is that value. Recording it on the state is
smaller than recomputing from the state as of the ending day, which the save does not keep, and it replays exactly,
since it is written by the same deterministic step every replay runs.

**Colouring.** Every ending but The shop is coloured by the cost paid most often (the marsh too, never light, since its
years alone are more payments than `LIGHT_MOST`): years (each keeping or calling back paid, renewals included), sleep
(each morning slept through) or memories (each forgetting), ties in that order. It counts payments, not units, because a
forgetting burns several memories at once. At most `LIGHT_MOST` payments in all gives the light version. Everyone else
is all right can only be sleep or light, since no keeping, calling back or forgetting is worked in it, so a scene keyed
on another of its colourings is refused by the content check (story bible: "two versions"). The shop is
coloured by the counter's record (below, "The counter's record"): few customers on the last morning for a poor record,
some for a mixed one, many for a kept one (design ruling on #1089, replacing #428's promises kept, which left the
ordinary customers out). The simulator reaches each by playing every route with the back room shut, declining new
promises at the counter once those broken and still owed reach the band's most (`sim/scenes/leanings.py`). Every
threshold is a placeholder the simulator reads out.

**One scene mechanism.** A scene keys on the ending through a `when` on `ending` naming colourings
(`{"ending": "the_shop", "is": ["few"]}`), and on the patron at its door through a `when` on `door`
(`{"door": "nine_nights", "is": ["wat"]}`, `"none"` for an ending nobody stands at). A listed `when` adds the other
conditions, so each thing the endings must react to is already readable:

- what was asked of each patron, through a `when` on `terms` (design ruling on #96). It reads the last job that paid,
  so a scene answering one job names that job's result beside it: Abner's day-276 releasing, his last, is
  `abner_maud_changing` standing `maud_changing`. A line about a job that need not be the patron's last names it as the
  `when`'s `job`, so it reads what that job was paid with (#1050): Bryony's Nine nights dusk lines about what Nan's
  keeping cost name `bryony_keep_gran`, which a later keeping of hers can follow;
- Kit sent to Saltcote, the later April count's plus one, through `wat_kit_cough` standing `kit_to_saltcote` (ruling on
  #98). No ending plays after the next April's count, so none shows the number;
- Nan living into the second winter, for her scarf, through `bryony_keep_gran` standing `gran_kept`, exactly while the
  count's `agnes` child stands;
- Abner's day-276 offers turned down: his last visit has no played day after it but the ending's, so the ending
  morning carries their echoes, `echo_abner_maud_changing` and `echo_abner_maud_water`, keyed on `declined` (#87), and
  they come whichever ending plays;
- which patrons' ways were started, for Spread thin's last week, through a `when` on `way`
  (`{"way": "wat", "is": ["started"]}`, states `unstarted`, `started` and `finished`, read from the pieces written on
  that patron's page, `app/gotobeds_app/engine/standing/pages.py`). A piece can still be written before the ending, so only scenes wait on it;
- where each of Mother Sedge's rings stands, for Wat's line in Spread thin, through a `when` on `ring`
  (`{"ring": "sedge_alms", "is": ["hung"]}`, states `unhung`, `hung`, `lapsed`, `let_go` and `released`, from the wall
  and `State.released`, `app/gotobeds_app/engine/back_room/wall.py`). Scenes only, as for `way`, and a mix's row `when`
  (Boots that fit reads Kit's ring), which `pick.py` reads through `ring_state` and `app/gotobeds_app/content/endings/checks.py` checks for a real ring.

A visit may not wait on an ending, a beat that waits on one is placed on or after the ending day, and
`app/gotobeds_app/content/data/story/endings.json` names each patron's ending, each pair's mix and the four other kinds once each. The simulator
reads out each run's ending and fails one whose id, colouring or door changes once reached, or that broke the rule when
reached (the marsh before the walk's dawn or any other ending after it, The shop with a working done, Spread thin with
a way finished, a patron's ending with no finished way or its own patron at the door, a mix with a patron's trust at 0
or below or a way its row requires not standing so). No run is steered to an ending, so the scenes waiting on one are
named as not checked.

Into the marsh is built (draft lines from canon): at dawn the back door open and the fog in as far as the brewing table,
the shop not opened; the colouring (grey long before your time, the lamp still lit, the blank labels); on the next clear
morning a figure on the causeway where Ebba stood; and, when Ebba's list holds names (a `when` on the hold's `names`),
the list pinned beside her notes with them on it. That scene shows the list itself beside its line, the names in the
shopkeeper's hand as her notes show them (design ruling on #217: a count of names is not the image); the scene's
`shows_list` asks for it, and the counter view carries the list's own fields. Its scenes are the ending row's `scenes`, which come that morning and
nothing else that day, since the walk falls on whatever dawn follows the night the years run out, which no played day
can name.

The shop is built: the last morning (its linctus known in three parishes, Mr Cobb's report clean, Hob's milk going sour
on time), its customers by colouring, Wat at the window if Kit went to Saltcote, and a new label in the shopkeeper's
hand beside Ebba's. That label is the counter's label row's own kept label, written by the scene's `keep_label` step
(`State.kept_label` holds the scene's id) and drawn as Sent home's named label is, in the shopkeeper's upright hand. It
reads "Chest linctus", the name Ebba's book gives it, and the words are the scene's `label` in content (design ruling
on #417).

Nine nights is built, and plays at the next year's nine nights, since the water is lowest then. Once the ending is fixed
the ledger and the wall are frozen, so the chapter skip from the ending day lands on the first of them, Tuesday 16 March
(day 408), with nothing passing but the dates. At dusk Bryony sets out along Ebba's way to the sundew, the route the
bible gives her; the lamp goes in the window and the back room stays dark, because the calendar closes those nights in
this ending. The nights pass in one skip to Lady Day (day 417), the ninth morning: Bryony's reports at the back door,
then Ebba in, muddy to the knee, then the colouring, then the patron at the door. What it reads, each through a `when`:
Nan alive (her finished scarf at dusk, and in the light version Bryony's answer when Ebba asks after her), Bryony's
terms for Gran's keeping (a sundew, from this same route, or nothing), and the patron at the door, a scene each for Wat,
Abner and Lettice. Its two played days come in every save, but their beats wait on the ending, so another ending passes
them with nothing shown. Smallest calls (draft): two played days rather than one per morning, with the reports gathered
on the ninth; the dusk in the afternoon slot; the sundew line naming Gran's keeping, since in this ending it is the only
job Bryony can have paid terms on (asking for the cottage or for herself ties her, which closes her way). For the same
reason no clause reads her keeping at seventeen: a Bryony who asked for it can never reach this ending.

Honest prices is built, on two played days. At dusk on the ending day Wat brings a bottle and honey, the shopkeeper
seals the calling at the waterline with something of Ebba's, and she comes up the causeway exactly as she went and stops
at the back step, which nothing kept can cross. The calling is told in the scene, not played as a working, since no
working is done after the ending. The chapter skip from that dusk lands on Christmas (day 327), a year after Kit asked
Wat to stop his keeping: tea over the step and the jars she says are mislabelled, the keepings you and Wat do for three
parishes, Mr Cobb at the back door, then the colouring, then Kit, then the patron at the door, and last the shopkeeper
steps out over the sill to sit beside her, because she can never come in (story bible, Story tab, "Honest prices").
Wat may never have shown the player the calling back (promised and lapsed, refused, or never offered), so the herald's
first line (`honest_herald_call`) and his line at the water (`honest_wat_water`) say what is true in every state, and the
calling splits on `hold: post` as Nine nights does: `honest_calling` at `far` and `near`, `honest_calling_step` at `step`,
where Ebba is already on the step and looks round (#1225). The close's years line for the third band reads
`close_years_out_third` there (she looks at you by the lamp and no more, since `honest_step` has already had her make room on the step), and the years
kept back (`close_years_edge`) are skipped in Honest prices and The broker, whose calling spent them.
What it reads, each through a `when`: Wat's terms, which set how the two of you price the work (a rarity, a secret, or
nothing); Kit's fate, one clause in every version (ruling on #106): new boots if he was let grow (`wat_kit_grow`
standing `kit_grows`), a letter from Saltcote (`wat_kit_cough` standing `kit_to_saltcote`), Wat alone with a black band
on his sleeve after the easy end (`wat_easy_end`), or otherwise Kit at the step, still nine, in boots that fit; and the
patron at the door, a scene each for Bryony, Abner and Lettice. The light version's own scene is the news of the
winters Ebba missed, told over the step, so its warmth comes from her and the shopkeeper, not from Kit being well.
Smallest calls
(draft): the calling at the ending day's dusk rather than a later night, and Christmas for the routine, since the
bible gives no date and the years, sleep and three parishes all need time to pass.

Something new is built, on the ending day alone, at dusk (day 284, afternoon), since the bible says only "in November"
and the ending day is 12 November (design ruling on #107). It opens on the bible's "all one autumn": every morning
Abner carried the cord you unpicked for Ebba out past the third post, so the walk-in lands as the end of a season. This
afternoon he comes back with the cord because she wasn't there; then Ebba walks in at the back door, over the step,
grey at the temples and coughing, ageing again from the March morning she left, and is cross about the back room. The
carrying is told in the scene, not played, since no working is done after the ending. Then Maud's fate, the colouring,
the patron at the door, and the night: she sleeps on the sleep you gave up, except in the sleep version, where you
don't sleep at all and, having slept on the sleep you gave up, she sits up with you at the counter (story bible, Story
tab, "Something new"). What it reads, each through a `when`: Maud's fate, in every colouring, each reading differently
(ruling on #107): released whole (`abner_maud_changing` standing `maud_changing`), Abner brings a new pie from her; let
out only to the grey hair (her last visit's ring left as it hangs, `abner_keeps_ring`, among them), she is cross with him
about the gate and has still only the one grey hair; never released,
it is still her twelfth of October, the same pie on his table and the same question about the gate; let go to the
water (`abner_maud_water` standing `abner_let_go`), Abner comes alone. Exactly one fate shows for every result her
last three visits can leave, read from the shipped visits, so a result added later fails the ending's tests. Then
Abner's terms for her whole release, the job no visit of his answers, and the patron at the door, a scene each for
Bryony, Wat and Lettice. The bible's light-version pie from Maud is her fate clause, the pattern the #106 ruling
set for Kit's boots, so it shows whenever she was released whole and never when she went back to the water; the light
version's warmth is you and Ebba looking the same age. Ebba's last words to Abner are not in it; he gives them at his offer.

Sent home is built, on two played days. At closing on the ending day Lettice fills the second of the two cups she left
on day 120. She doesn't drink: the first cup is hers, the one she drank from in spring to forget her brother, and
drinking again would cost her someone else, so it stands empty beside the shopkeeper, who drinks to Ebba from the second
and forgets her (ruling on #108). By morning a row of labels has gone blank. The forgetting is told in the scene, not played as
a working, as Honest prices tells its calling, and it is paid here rather than mid-year (design ruling on #101). It is
written into the save as the ending's own scene steps: the drinking blanks every recipe's label (`State.forgotten`, so the
counter's row of blank labels shows them) and sets `State.forgot_ebba`, after which the page names nothing as hers (the
row of jars, her notes in the grimoire, her recipe book while the county has it). On a foggy morning at the end of
November (day 302, a fog day in the calendar's weather) a woman comes in the front door who knows every jar, calls the shopkeeper by name and asks why the sign is in their handwriting. Memories are
always heavy here (story bible, Story tab, "Sent home"), so every version has her write the blank labels back in, which
clears them from the save; the memories, years and sleep versions keep one label the shopkeeper can't place, years and sleep adding their own sign (the
face in the glass, four in the morning), and the light version's kept label is in the shopkeeper's own hand with her
name on it. The kept label is written too (`State.kept_label`) and stays beside the counter's row of labels, in the
light version with her name in the shopkeeper's hand. Then the patron at the door, a scene each for Bryony, Wat and Abner, and last she has two cups down before
the kettle boils. What it reads, each through a `when`: Lettice's own forgetting, over the cups, in every version
(`lettice_forget` standing `brother_burnt`, or not), exactly one clause for every result the shipped visit can leave;
and the promise the shopkeeper made over the cups on day 120 (`lettice_offers_cups` standing `cups_kept`, the only
result that finishes her way, so every save that reaches the ending), which she says she kept on their slate. Led home
reads it the same way.
The price she names when she offers the cups (in both openings, `lettice_offers_cups` and `lettice_cups_again`) splits the same
way (#797): `lettice_forget` standing `brother_burnt` hears "this time you'd be the one paying it, not me", and every other
result it can leave, including none, hears "you'd be the one paying it" (`lettice_cups_price_yours`).
Every scene that splits on `lettice_forget` follows the same rule (`sent_cups*`, `sent_lettice*`, `spread_lettice*`,
`led_cups*`, `led_lettice*`): `brother_burnt` hears the brother version, and every other result, unmet and owed included,
hears the remembering one (a derived test covers every result a save can hold, scene by scene).
Spread thin's Lettice visit with her way unstarted is the exception: it comes only when her boy was helped or her
forgetting was burnt (`spread_lettice_forgot_unstarted`, or `spread_lettice_boy_forgot` after his line, so she doesn't come
in twice) or not burnt, whether declined, put off, never asked or unmet (`spread_lettice_remembers_unstarted`,
`spread_lettice_boy_remembers`, which reuse the started way's remembering line), so every save hears one of the two;
the other three are variants of `spread_lettice_remembers_unstarted`, first match first. Where the forgetting was
burnt, the boy's second-post lines say the man he talked to has gone (`spread_boy_asked_gone`, `spread_boy_walks_gone`,
variants of `spread_boy_asked` and `spread_boy_walks`): Lettice no longer knows whom he means.
Lettice's line over the cups, which every version shares, never names her brother, since in one version she no longer remembers him; the
shopkeeper's narration does. Smallest calls (draft): the cups at the ending day's closing; every recipe's label blanked
rather than only those made, so the row the line promises is there in every save; and the mastery the blanking reset
staying reset once the labels are written back, since nothing is made after the ending.

Spread thin is built, as a last week at the counter (story bible, Story tab, "Spread thin"). It has to read as the
honest result of spreading yourself thin, never a punishment, so every patron who comes in was partly helped and says
what that help came to, nobody scolds, and the last morning names the cause: you held on hard enough to bring Ebba to
the first post, and no way was finished to bring her the last few yards. On the ending day's morning Ebba's notes
have every page you wrote on stopping partway down, the rings still hang on the wall while any keeping stands
(`hold` `spread` above `none`), and, when the mark stuck two weeks or more running at any point in the year (`hold`
`longest_stuck`), the sexton chalked the same mark for weeks earlier in the year. It reads the longest run, in the past
tense, because by the ending day the work has wound down and the mark as it stands can't be stuck (design ruling on
#388); the line names no season, since the run the simulator finds falls in mid-March, in the calendar's thaw. The week
runs from Lady Day of year two (design ruling on #109), since the bible has Bryony bring the basket on her way to church
at Lady Day, and the year-one Lady Day is long past: Bryony on day 417, Wat on 419, Abner on 421, Lettice on 423, each only when their way was started
(a `when` on `way`; Bryony's always is). Ebba stands at the first post on day 429, the first clear morning after Lady
Day, because the calendar's fog leaves no clear morning between late October and March, and the colouring follows: the
sleep version opens on the shape seen from the counter at four in the morning, the light one closes on next year's
almanac. Each patron's fate is a clause keyed on its own result, in every version (ruling on #106), exactly one for
every result the shipped visits can leave. Bryony's wedding maps on whether the year-one wedding happened (ruling on
#109): where it didn't, she marries Tom at this Lady Day after all, in her wedding dress, because she called it off
herself (her fate read by the entries her day-54 news writes, so by either visit) or Tom's cough put it off (`tom_cough`); where it went ahead she is already a
wife and brings the basket one last time. Whether she could still walk the route reads whether she ever asked for a
keeping (a `when` on `asked`); a tied Bryony says she can't, without looking at you. Kept at seventeen
(`bryony_asks_seventeen` standing `bryony_kept`), she is a year older by the parish book with the face she had at the May
fair, her ring still on its peg; every other result of that ask leaves her as the other clauses say. Wat's line on Mother Sedge's
keepings keeps the bible's sting where it is true, read from where each of her rings stands (a `when` on `ring`): once
any lapsed, he has found someone else to renew them, "the wrong one included" when the almswoman's ring, the one kept
for the wrong reason, is among those that lapsed; with none lapsed, his trade goes to a woman in Coldhythe. Kit grown, at Saltcote, given an easy end or still kept and nine, as Honest
prices reads him; Maud's four fates, as Something new reads them; Lettice's forgetting of her brother, her boy still
walking, then Lettice herself walking in her sleep. Helping her boy (asleep on the tea, or home from the reeds since she
followed him) brings her trust to close on top of her confession, and her cups then finish her way, so those two fates
come only when her way is unstarted: she comes in that morning for her boy alone (design ruling on #389).
Ebba's figure moves to the first post on day 429 (a `figures` entry on the ending).

Everyone else is all right is built, on three played days. On the ending day's afternoon people come in who don't need
anything much, and each patron's fate is read from that patron's own result, in both versions (ruling on #106: a clause
for every fate the ending touches): Bryony told Tom no again at the harvest supper and sleeps; Lettice has told the bar
about the door; Wat asked Kit what he wants for Christmas; Maud made Abner rehang the gate, or, walked to the water,
Abner slept till it was light. Each clause reads the entry on Ebba's list that met the fate (a `when` on `fate`), so its
lines hold whichever route came: Bryony's by her day-54 news after `bryony_tom_cough` (`bryony_told`) or the second
chance eight days before the wedding, `bryony_tom_again` (`bryony_told_again`); Lettice's by the coat burning, at
`lettice_coat` or, when she said what she did at `lettice_coat_held`, at her next beat (`lettice_coat_burns_late`, on
day 31); Wat's by Kit released at `wat_kit_grow` or its make-up `wat_kit_again`; Maud's by `abner_maud_changing`
(`maud_changing`) or `abner_maud_water` (`abner_let_go`), each with its own clause. Gran's release and letting the
cottage go have no clause: each waits on a visit whose every reply is a keeping, which rules the ending out. Then Cobb's April count of forty, Agnes growing in the
lane (`bryony_keep_gran` unkept), and, with all four names written (a `when` on the hold's `names`), the chalk on the
church door moving and Hob's milk turning. On the next clear morning, Tuesday 9 March (day 401), the date Ebba walked out and the first day after
the ending the calendar lists no weather for, the causeway is empty to the last post; the shopkeeper writes their own
name on the last line of Ebba's list, shown beside the scene. In the sleep version it is four in the morning at the
counter and they can't tell whether what they feel is relief; in the light version they slept, and stand in the open
doorway. On the Friday (day 404, a cart day) Josiah passed a woman on the Coldhythe road at first light who wouldn't
give her name or take a ride, and the game says nothing more (story bible, Magic rules, Decisions, "Hardest ending":
released means free, and free includes not coming back). Smallest calls (draft): the village on the ending day rather
than a last week at the counter, and the clear ninth of March for the empty causeway, since November has no clear
morning after the ending day. The window draws that morning's causeway empty, since this ending moves Ebba off it from
day 401.

The broker is built, on two played days. At dusk on the ending day Wat brings the bottle and you seal the calling at the
waterline, as in Honest prices, and Ebba comes back to the back step still kept; Abner, with a lamp, quotes Ebba's page on
Maud: a keeping can be let out a little at a time, like letting out a hem. Kit's fate and Maud's fate are told there, one
clause each for every result their visits can leave (ruling on #106), read as Honest prices and Something new read them,
and Abner's terms for Maud's whole release are answered beside `maud_changing` (#188). All winter you let the calling out
a little each evening, and at dusk on Candlemas (day 366) she crosses the doorstep; the queue at the back door has Mr
Cobb, the inspector, in it, because you are the only one in the fen who can keep and release both (story bible, Story
tab, "The broker"). Years against sleep always decides whether she stays, as the bible says (ruling on #258): years
heavier (the calling's price, ties included, as colouring ties go), she stays; sleep heavier (the releasing's), she goes
free at four in the morning, out of the front door toward the Coldhythe road. A scene reads that through a `when` on
`heavier` (`{"heavier": ["years", "sleep"], "is": ["years"]}`), naming any two distinct costs and which of the two was
paid more often, by the payment count and tie order colouring uses (`app/gotobeds_app/engine/endings/colour.py`, `heavier`), so a later ending
that compares two costs adds no token; the costs move until the ending is fixed, so the content checks refuse one in a
`when` that names no ending (`heavier_unended`), and a list that is not exactly two distinct known costs. Memories never decides: when it is the
heaviest cost it only adds its sign, the blank labels, which she writes back in if she stays and which stay blank if she
goes. Light: she stays, and you turn Mr Cobb away. She has crossed the doorstep in every version, so Ebba is off the
causeway from the ending day (ruling on #258). Abner's line for #90 is not in it.

Led home is built, on two played days. At closing on the ending day Lettice fills the two cups and you drink the second,
as in Sent home, with her clause on her own forgetting, and the forgetting is Sent home's too (owner ruling on #111: one
drink, one effect): the scene's step is `forget_ebba`, so every label blanks and `State.forgot_ebba` is set. She still
"knows her recipes without knowing why", since the grimoire keeps every fact. At dusk on the first of the next year's nine nights (day 408) Bryony asks for the lamp in the window and won't
say who it is for; she wears the scarf Nan finished if Nan was kept, or Nan's shawl if not (one clause for each result
Gran's keeping can leave), and is back before the lamp burns down with a woman who was already on the causeway, let go
because you stopped minding. Memories are always heavy here, as in Sent home: she writes the blank labels back in while
Bryony tells you who she is (`write_labels`, in every version). In the light version you believe her before Bryony
finishes; in the others you still aren't sure by the last label, and years and sleep add their signs. She stays to help.
Ebba is off the causeway from day 408.

Boots that fit is built, on day 408 alone, the dusk the nine nights would have started: nobody walks Ebba's way, because
Wat's work filled every night. The row keeps Kit still kept, so his fate is that one clause: Bryony tied his ring herself
when Wat let him go at his February renewal, which ties her and closes her way, and in the light version she let it go
again by late March and he has outgrown his boots, her way still closed (the bible's light line). Ebba stands no nearer
than at Martinmas (no `figures` entry of hers), and the colouring closes it (years: grey before forty, Bryony buying the same tonic).
No tied flag shows on Bryony's page, so her line says it. The row also needs Kit's ring hanging at the ending (ruling on #1088):
a Boots route that let the ring give way at Michaelmas ends in Honest prices instead. Measured: no seeded policy run moved
(69 runs at 3 seeds, the same ending each, base against branch), the route floor is identical, and the steered Boots route that
leaves the ring unrenewed is the one that moves.

Every mix reads both its patrons' terms where nothing earlier in the run has (ruling on #258). A job's terms are answered
at the patron's next visit, so only a patron's last job, with no visit of theirs after it, is left to the endings; today
that is Abner's day-276 releasing alone, which The broker reads. A test fails when a mix leaves such a job's terms
unread (`app/tests/ending_contract/mixes/test_mix_terms.py`).

What follows the last scene is the close and the end card: "The ending acknowledges what the player did, then ends".

**An ending's fiction is a field, so a beat can belong to every ending that shares it.** What is true in an ending's
world and more than one ending could share is listed on the ending's content as `fiction`, from a closed list in code
(today `three_parishes`: the back room serves three parishes). A scene keys on it through a `when` on `fiction`, naming
colourings, and comes in whichever ending reached carries it, so a later ending claims the beat by listing the fiction
and placing the scene in its own routine, never by a check against an ending's id. The first is the Assessor at the
back door (ruling on #179).

- **Rejected:** an ending recomputed live after it is reached. It let a working after the ending day change a colouring
  already shown, the `docs/decisions/principles.md, "Every shown number comes true"` failure.
- **Rejected:** refusing every command once the years reach 45. The previews still offered the night's end, and the
  walk had no scene (#217).
- **Rejected:** a field on the ending for each thing it reacts to (terms, Kit, Nan, declines). Each is already a
  condition a `when` can name. A fiction is different: it is something the ending decides, not something it reads.

## The ending acknowledges what the player did, then ends

Cold playtest 4 found the finale touched none of the player's choices, and play then ran on into empty days with no end
card (owner, #758). So every ending closes the same way: its own scenes, then the close, then its closing image, then
its end card, and play stops.

**The close** is the endings content's `close`, played before the first of the ending's `closing` scenes in that slot
(`app/gotobeds_app/engine/endings/close.py`, `with_close`). It is ending scenes keyed by `when`, as `spread_bryony_wed`
reads `tom_cough`, so it adds no system; it is listed on the endings rather than placed on played days only because one
scene can be placed once and the close belongs in every ending's last slot. Each group plays the first of its scenes
whose `when` holds (the "first that applies" of a visit's news), unless the ending is in its `skip`:

- the finale, one beat for each major thing the player did: the years spent (keyed on a band, and silent when years
  colour the ending, whose colouring already shows them), the years kept back at the edge (`{"years": "left", "is":
  ["edge"]}`, the same function as the workings-to-spare figure on a working's price, `standing/costs.py`, `at_edge`),
  Lettice's cups, Abner's offer to carry something out (`abner_carried`, a pick at his offer), and the empty fifth line on
  Ebba's list;
  The cups' second offer (`lettice_cups_again`) stands in the first offer's beat, so a scene keyed on `lettice_offers_cups`
  already reads either offer; the kept scenes that say the cups stand unclaimed step aside for their `_again` sibling by
  asking the second offer `unmet`, and Lettice's own line for the cups given back has a variant of its own
  (`close_cups_home_returned_again`: she asked twice, and was cross for a fortnight, not a week);
- the epilogue pool: one line per other choice, at most `most` of them (four; never more than five, which the parser
  holds), the first groups that hold in data order, so every replay plays the same ones. The order is the design
  session's: a person kept or called back first, then what was refused to someone's face, then releases, then counter
  fixes, then the browband every calling run has. Each pool group carries a `kind` (kept, refused, released, fixed, browband, asked), and a test holds the data in that order. Kit has two
groups: the kept one says where his ring stands (a `when` on `ring`: hung, or lapsed) beside what was done for him, and, with the
ring hung, whether the renewal was done by you ("same as last time") or never done (`epi_kit_kept_warm_first`, whose `when` is the
exact complement of the kept line's on `wat_kit_renewal`); the released one says how Wat's last cough visit ended (Kit's grave,
`epi_kit_ended_*`, or Saltcote, `epi_kit_saltcote_*`). A group skips the endings whose own scenes already say it (Kit in
  Honest prices, The broker, Spread thin, Boots that fit and Everyone else; Maud in Something new, The broker, Spread thin
  and Everyone else; Lettice's forgetting in Sent home, Led home and Spread thin; Bryony's wedding in Spread thin and
  Everyone else). The almswoman's release plays in Spread thin too: Wat's lines there about Mother Sedge's rings say who
  renews them, never that she was released, so nothing would be said twice.
  The lines name the rings still `hung`, not the ones that `lapsed`: a ring renewed in year one falls due again on 15 or
  19 March (days 407 and 411) and the wall froze at the ending, so Wat has someone in Coldhythe renew it, while a ring
  that lapsed gave way in year one and the ferryman, the miller's girl or the almswoman is already told as gone
  (`echo_sedge_ferry_gone`, `echo_sedge_girl_gone`, and for the almswoman `echo_alms_ring_down` where the player let it
  give way, `echo_alms_promise_lapsed` where a release was promised and left undone, and `echo_sedge_alms_gone` where
  her ring gave way by neglect: the year tells every way hers can lapse, on day 54). One scene per set of hanging rings, and
  `spread_sedge_none` when none hangs.
  The same line holds for Maud's yesterday release (`maud_yesterday`): where Abner released it, the "still the twelfth of
  October" scenes of Something new, The broker and Spread thin step aside (`variants`) for a sibling in which she asks him
  how he got the latch to sit straight, the question `abner_maud_remembers` gives her. In Spread thin that sibling
  (`spread_maud_yesterday`) keys Abner's way unstarted and brings him in itself (`spread_abner_in` at its head): with
  the yesterday released, a started way puts his trust at 4 by his offer's day, the offer comes and either answer
  finishes the way, which is never Spread thin, so the scene could not come keyed on a started way (#1089). Spread thin has no Maud scene for
  the water never asked: `abner_maud_water` is asked on its day whenever Maud's years stand where these scenes need
  them, and nothing writes her years after day 220, so the water is never `unmet` there (#1089).
  Josiah's refusal (`epi_josiah_refused_warm`) stays in the first refused group with Ivy's and Amos's, where it was. His other
  lines have a pool group of their own, kind `asked`, last in the pool so that it fills only a slot the heavier groups leave spare (placed earlier it displaced `epi_wedding_off_warm` and `epi_maud_grey_marsh` on sim runs; the cap is unchanged): the shawl
  called (`epi_josiah_shawl_*`), the call promised and let lapse (`epi_josiah_promise_warm`, a `lapsed` condition on
  `josiah_shawl_owed`) and the ask put off, never answered (`epi_josiah_unanswered_warm`, `josiah_shawl` `left`). His
  ask has one owing pick, so its `none` is always the lapsed promise and never means unanswered; the put-off ask records
  `left`. The marsh has no line for either lapse (#1089): in every run searched, the walk into the marsh came before his ask
  on day 261 or through his own calling, so no marsh save was found with his promise lapsed or his ask put off.
  No refused-Josiah or whole-Maud marsh epilogue: after day 255 only Josiah's calling pays years (proof in #1150).

An epilogue keyed on what a keeping did also keys on every later beat that lets that keeping go (playtest 6 forgot Moss
and still heard her wait on the step; design session, #992). Moss's two lines play only while Hob's forgetting has not
been burnt (`hob_forget` unmet, none, declined, left or owed). Once it is, Hob's own line plays in her place: with
the pup kept, a basket put down by his stove; with it lost, narrated, him whistling down the drove and not waiting to
see what comes. Her group also tells the ask that never made her a ring, each by its own key and none beside another: refused (`declined`), put off (`left`) and promised then let lapse (`lapsed` on `hob_moss_owed`; her ask has one owing pick, so `none` is always that lapse), so a lapse never reads as a refusal. A content check holds it for every close scene
(`content/endings/let_go_checks.py`, `let_go_unkeyed`): a condition on an outcome that ties, releases or calls back a
ring, where a visit's reply or a scene `lets_go` of that ring (a forgetting's reply lets go when burnt), needs a
condition on that beat too. A later beat whose `when` pins a beat to states the scene, the outcome's visit or the
outcome cannot stand in is passed over, since it cannot follow: Abner letting Maud go waits on his years beat standing
where Maud made whole cannot.

The same check holds the other way for a pool group: for each variant of its scenes (the same conditions on anything
but a beat), every outcome the forgetting that lets the ring go can burn to has a scene keyed on it
(`let_go_unplayed`), so a new burn outcome cannot leave the group silent.

Who is in the last scene picks a variant, through fictions on the ending rows: `ebba_home` (Ebba back and knowing you:
Nine nights, Honest prices, Something new, The broker), `ebba_stranger` (back, and a stranger to you: Sent home, Led
home), `ebba_away` (not back: The shop, Spread thin, Boots that fit, Everyone else) and `you_stayed` (every ending but
the marsh, whose variants key on its own `ending`). Lettice speaks her cups line only when she is not already the patron
at the door; otherwise the narration says it.

**The closing** is each ending's last image, kept where it had one (The shop's label, Sent home's kettle, Led home's
jars, Everyone else's carter on the Friday, the marsh's list) and written where it had none. Ebba speaks one line, in
her hand, at the close of each ending she is present in, and nowhere else (owner, #758): the line's `hand: "ebba"`
draws it in her notes' slanted violet face with no portrait, never keyed on who speaks. In The broker where she goes,
the line is a note left on the counter.

**The end card** follows the closing slot: the ending's `name` and its `end_card` line, the first that holds, a plain
record in the past tense. Once that slot is done, or passed, play is over (`over`): the engine refuses every command
`game_over` and the page shows the card, with Menu as the way out. Nothing new is stored: `State.ending` and the slot
holding the ending's closing scenes say it. The simulator stops a run there, fails a run that plays past its closing
with no card, and reads out how many epilogue lines each ending plays across the policies (`sim/story/close.py`).

- **Rejected:** a stored "finished" flag. The ending fixed and where its closing is placed already decide it.
- **Rejected:** the calendar's closures (`closes_in_ending`). They shut slots and say nothing about the end of play.
- **Rejected:** a copy of each epilogue line per ending. The pool keys each line on one choice and lets the endings share
  it.

## Once an ending is fixed, play is its own scenes

The year after Martinmas exists only to reach the nine nights' dates (design ruling on #105 and #217, 2026-12-01), and
play stops at the ending's end card ("The ending acknowledges what the player did, then ends"). Once
`State.ending` is set, `apply` accepts only `Next`, `EndSlot` and `WaitFor` (anything else is refused
`ending_reached`), and every listing of work, making, sourcing, staying up or sitting offers nothing, so no preview
offers what the engine refuses (`app/gotobeds_app/engine/endings/after.py`). The years cannot move, so the walk into
the marsh cannot come after another ending. On any day after the one the ending was fixed on, only the beats whose
`when` is about that ending come (it names it by `ending` or `door`, or names a `fiction` its content carries); the riders (Ebba at the back step, the Assessor, her post's report) do not.

Nothing is forecast that will not come (#1186): every day the page shows then carries no village day name or event (`veiled`), so neither the strip, the End preview's landing day nor the day label names a villager; the strip shows no feast but today's, the cart line is not said, and the Assessor's plaque has no next visit and no warning, and the calendar sheet expects no one, brings no goods and tells no rumour on any day after today, and a rumoured day says nothing at all, not even "Nothing heard", which would promise that the village still talks of days to come. The day's date, moon and feast stay. A save's summary names no village then either, and once play is over it carries the ending's own title (`ended`, as its end card has it), which Continue and the Saves board put after the date; between the ending being fixed and its card they say the date alone. Into the marsh was already silent: the walk blanks the strip from its day on.

No ordinary customer's pool echo plays once an ending is fixed (#1083): `pool_state` reads quiet, so a let-down whose window takes in the ending day shows nothing that morning and the freeze check has no `pool_echoes` change to refuse.

**A return queued for the morning an ending is reached plays first** (design ruling on #487). A set-aside remedy's return
scene is queued on entering the morning, before the dawn reaches the ending. The ending is not fixed while one still
plays: its hand-over (results, trust, what the villager lets go) is made first, and the ending is picked from the save
after it, so a hand-over can move which ending is picked, and nothing is left to play after the freeze. On the marsh
walk the return comes ahead of `marsh_dawn`; the years price line ("At dawn you walk into the marsh") stays true, the
walk still being that morning's. The same holds on the ending day of any other ending.
A walk morning that showed a return opens with its own dawn (`marsh_dawn_returned`: the visitor's bell still swinging,
the front never bolted), picked by a `when` on `returned` (`State.returned`, set when a return scene goes: whether one
was shown this day), so "nobody unbolts the front" never follows a villager who came in at it. Its lines fill the
visitor's called name.

**Every scene that waits on an ending comes in a steered run, nightly** (design ruling on #318). The nightly
simulator's `--endings` job takes each scene whose `when` names an ending, its colouring, its door or a fiction it
carries, and searches steered runs for one that brings it (`app/gotobeds_app/sim/scenes/endings.py`). The search tries
the routes on file to that ending, with the scene's other conditions steered ahead, the patron at its door or a started
way's patron served for trust, and a leaning in what it pays. Where a scene needs more, it then tries each other way
its conditions can be steered (each state they name, a kept result through each reply that leaves it, a term taken on
each visit that offers it), any ring it waits on gone (never hung) left unrenewed, two or more rings it waits on hung together (Mother Sedge's pair share a night) kept by declining the visit that hangs them and staying up, on that night even when its morning brings somebody (they come in the afternoon), any recipe it waits on made where the day
slot would otherwise end (The shop's linctus mornings), and the leaning toward the one colouring it
waits on (`app/gotobeds_app/sim/scenes/leanings.py`): for sleep, staying up on every night whose morning brings nobody,
which is sleep paid and never a working; for memories, every forgetting worked, no years paid, and a night or two
stayed up, on a night the rules offer it (work owed), so memories still lead; for light, no ring renewed; and for The shop's customers, every
route on file with the back room never opened. A route may renew each ring only on the last night it holds and burn
each forgetting only on its due night (`works_late`), a real way to play, since the screen offers both every night until
then: Spread thin's late route with Lettice's forgetting renews Mother Sedge's rings on nights 42 and 46 and burns the
forgetting on night 51, so the readings of 21 and 28 March both stick and its stuck chalk comes. A scene no run brings fails the job. The pull request's
sweep checks only that every ending is reached (the route floor) and prints `per-scene: nightly`. **Per-ending reach in
CI stands in for per-scene reach only between nightlies, never in place of them.** A scene the search
can't bring yet is held in `app/gotobeds_app/sim/scenes/endings_held.json` under an issue asking for a design ruling.
The list may only shrink: a held scene that comes fails too.

An ending with no scenes yet must not skip silently (ruling on #217, 2026-12-01). Whether an ending has scenes is
derived from content, by the same lookup that lets a beat come after the freeze (`has_scenes`), never listed. Until it
has, its ending day's afternoon ends on one plain card naming the ending reached and saying its scenes aren't written
yet, a scene the ending lists as its `card` and that has no `when` to hold it back. A content check fails when an
ending has no scenes and no card, and when one has scenes and still ships its card, so the card goes as the scenes land;
every shipped ending now has its scenes, and none ships a card.

The wall and the ledger freeze as they stood: a dawn lapses no commission, gives no ring way and brings no sourcing, so
nothing falls due and the previews list nothing due. With nothing open, the chapter skip waits on neither, retiring for
the skip after the ending only the rule that it stops on a ring's slack window (#91); before the ending day it holds. A
skip or wait from the ending day to day 408 shows nothing passing but the dates and the ending's winter passage (below), and an empty morning with work frozen
on the ledger passes on its own. The simulator fails any command, once an ending is fixed, that changes the save beyond
the time (day, slot, hours, beat, turn), the scenes it records seen, and what that ending's own scenes write: the
grimoire entries learned on them (the shopkeeper's line on Ebba's list), by their being shown, or by meeting someone in
their cast for the first time (Cobb at Honest prices' back door at Christmas, when the save never met him before), and
their `step`, exactly as the engine's `scene_step` writes it (Sent home's forgetting and labels). A control used after the ending is not recorded as introduced (`used` in `app/gotobeds_app/engine/counter/introduce.py`): nothing teaches then, and the record would be a change the freeze refuses. An ending's own
scenes are the beats that come after it is fixed, by the same lookup (`about_ending`): a `when` naming its `ending`,
its `door`, or a `fiction` it carries. A scene's `step` is one of a closed list in code, and the
content checks refuse it on a scene whose `when` names no ending (`step_unended`). Once an ending is fixed, a played day
whose beats all wait on another ending has nothing that comes, so its slots pass on their own and the skip shown runs
on past it: one ending's days never stop another's skip. The page shows no commission and no shelf to put
in order once an ending is fixed, and the wall's rings with no due day, so no deadline is shown that never comes and no
clue is offered that could not be recorded. Whether a way can still be finished collapses to what is recorded
(`app/gotobeds_app/engine/passing/reach.py`): trust, asking and a commission still on the ledger stand as they are, and only the ending's own
scenes count as still to come, so Ebba's notes never show a way open that nothing could finish.

**Martinmas is seen coming, and an ending that jumps says where it lands** (#994, design rulings 2026-12-13). From four
weeks before the last day for work, Martinmas, the day before `endings.day`, through that day, the day label under the
week strip ends on one line: "Martinmas, Wednesday 11 November: the year's grazing ends, and what you've begun by then
decides the winter." (`endings.coming` in `app/gotobeds_app/content/data/story/endings.json`: the line and how many days ahead; the state's
`week_coming`, gone once an ending is fixed or the walk is certain). It is true on every route, the endings that do not
jump included. The strip names Martinmas in amber on its cell (`WeekDayView.last_day`, keyed on `endings.day` minus one,
never on the feast's name). The cart line stays under the strip. On the ending day, every ending whose scenes jump past
it opens that morning, after one shop line that says the work is done ("Martinmas is over. What you've begun by now will have to do for the winter."), with a herald naming the date its next scene falls on: one scene per ending
keyed on it for each of the two, in the voice of someone already met (Bryony, Wat, Lettice, Amos for Spread thin, the shop's narration for
Everyone else is all right); the broker's is Abner's date line closing `broker_calling`. The pass from the ending day then
says the ending's winter passage after the composed line: three to five full sentences in the shop's voice, the last
naming the herald's date (`docs/decisions/days.md`, "Every played day is worth playing"). The composed line opens "The winter passes." and reads as the overview, the passage's pager breaks before the ending's first scene, and a feast the passage does not tell stays in the composed line (Everyone else keeps Christmas). The scenes on the landing day
no longer repeat that date. A content check fails an ending that jumps with no passage, a passage whose `day` is not where
the jump lands or whose `herald` is not a scene keyed on it on the ending day (`content/days_passed/passage_checks.py`),
and the simulator fails a herald whose speaker was not met before it (`herald_unmet`, `sim/showings.py`).

## The counter's record

**One whole-year reading of how the front counter went, banded, for every line that judges the counter** (design
rulings on #1089, 2026-12-13). It is a pure query over fields every save already holds
(`app/gotobeds_app/engine/standing/record.py`), with no windows, so nothing is stored and `FORMAT` does not move.

- **Serves:** every diagnosis served, ordinary customer or patron. A serve is right when its reply meets the real
  problem (`Reply.met`) and wrong otherwise, giving what was asked included: the other reading tried (an ordinary serve
  wrong only when it worsened or harmed) treats the game's main skill as optional for ordinary customers, and under it
  the players who answer wrong on purpose land kept. Ask picks and trades are not serves.
- **Broken promises:** a yes the shop did not deliver. An ordinary customer's promise let go or lapsed, and a patron's
  promise that lapsed; a commission let go counts the same as one that lapsed, with no half weights. A patron's or
  customer's visit turned away or declined promised nothing and does not count: turning work away is allowed, and the
  echoes already tell a let-go from a lapse.
- **Bands:** `kept` at 75% right or more and at most 5 broken; `poor` under 50% right or at 8 broken or more; `mixed`
  otherwise. The kept edge on broken is a calibration: it sits above what the designed squeezes cost a near-perfect
  player (the diligent player's 1 to 4 broken are the week-1 camphor squeeze and the one mustard lot), with a margin,
  and is not set at the luckiest seed. A year with no serves is never kept: its share right is unmeasured, not whole
  (design ruling, 2026-12-13), so it is mixed unless 8 broken make it poor.
- **Cause:** a poor record carries the edge it tripped, `wrong`, `broken` or `both`; a line that claims a reason keys on
  it. Patron against ordinary needs no value of its own.
- **How content reads it:** a `when` on `{"record": "counter", "is": [band, ...]}`, or on `{"record": "cause", "is":
  [cause, ...]}` (`"none"` for a record that is not poor), on the same band pattern as `years` and `hold`. A scene may
  wait on it and a visit may not, since every serve and lapse moves it. In an ending scene it reads the record as it
  stood when the ending was fixed, since nothing at the counter moves after that.
- **Reference set:** the careful, diligent and yes-to-everything players land kept; the obliging player and the players
  who answer wrong on purpose land poor (`wrong`); the shut-door shop player lands poor (`broken`). The route-steering
  policies are not calibration, but their poor is true of what they did, so none is excluded.
- **Lines keyed on it:** each group plays exactly one scene per band or cause, except where noted
  (`app/tests/ending_contract/record/test_record_lines.py` walks every cell).
  - The shop's last morning keys on the cause for a poor record and on the band otherwise. Mr Cobb's clean report
    stays only beside a mixed or kept record: `broken` plays the morning without it, `wrong` and `both` swap in the
    middling linctus line, and a poor record with no linctus made drops the report too. Mixed and kept read the same.
  - Led home's closing reads the band: kept has Ebba say she can see the shop was kept, mixed has her say only that
    Bryony tells her it was kept open, and poor drops the praise from the morning's narration too (she helps open the
    shop and moves the jars) and says the same open line.
  - The broker's closing, stays and stays-light, keys on the cause: `none` and `broken` keep Ebba's line, `wrong` and
    `both` use the hang variant, which tells the keeper they will get the hang of it. The goes closing reads no record.
  - Deliberately none: a poor record has no line of its own that blames the keeper, and a record poor for broken
    promises alone changes nothing in the broker's close, since a broken promise is no verdict on the remedies.
  - Wat's last-morning line on the easy end promised and let lapse (`shop_kit_easy_end_lapsed`) reads no band or
    cause: the lapse is a fact about Kit, not a verdict on the counter. It is keyed on The shop alone, and a test
    holds it there because its dates (the plea on 6 October, the ending day 12 November) are only true in that ending.
  - An ask put off and never answered is a different fact from a promise that lapsed, and a lapsed promise stands
    `none` too, so Wat's line on Kit's cough (`shop_kit_unanswered`) also reads `lapsed` as `never`; Abner's on Maud and
    the water (`shop_maud_unanswered`) needs no such key, since that visit has no promise to lapse. Both are keyed on The
    shop alone: the other endings carry their own lines for the same standing.
  - Mr Cobb's bottle for his wife's step (`cobb_bottle`) is priced in the two endings that show him. At his Christmas knock
    in Honest prices one of three scenes plays (`cobb_back_door` for the bottle made, `cobb_doorstep_linnet`,
    `cobb_doorstep_left`), each with its own line between his two opening lines and the ask; in The broker one line
    follows his place in the queue (`broker_cobb_made`, `broker_cobb_linnet`, `broker_cobb_left`). The three Honest prices
    scenes are plain scenes, not a base with variants: the bottle stands in no other state that comes, so a base's
    "otherwise" run found no save to read it and the branch check failed it.
- **The simulator's obliging leaning:** the ending-scene search's shop leaning (`sim/scenes/leanings.py`) steers the
  obliging player to decline new promises once broken plus owed reach the band's most, so `shop_some` and `shop_many`
  come beside the poor `shop_few`.

## Endings read where Ebba stands

**A scene that tells Ebba arriving, or Bryony or Abner fetching her from the causeway, plays only while she is still out there**
(design rulings on #1089, items 5 and 6, keying only). It keys on the `post` reading of `hold` (`far`, `near`, `step`:
`docs/decisions/marsh.md`, "Ebba comes up the causeway with the forbidden work"), the same reading the regulars' front-door
signs use.

- **Nine nights:** `nine_dusk`, `nine_mornings` and `nine_ebba_in` play at `far` and `near`. Bryony walks out past the
  third post to fetch her, reports how far she got, and brings her in muddy to the knee; where Ebba already stands at
  the back step there is no one out there to fetch, so all three are silent. At `step` the one-line scenes `nine_dusk_step`, `nine_mornings_step` and `nine_ebba_in_step`
  play instead (day 408 stays a played day, with no new line on the morning; the Bryony-at-the-step lines are not
  repeated), and `nine_sundew_paid`, which tells the sundew route, plays only at `far` and `near`.
- **The broker:** the calling's arrival line (`broker_ebba_step`, now its own scene between the dusk and Abner's lamp)
  plays at `far` and `near`, where the calling brings her to the step. Where she has stood there for months it is
  silent, and `broker_ebba_still` plays in its place (`step` only): the calling has not moved her.
  The scene that closes the calling, `broker_calling`, is still the herald and still ends on Abner's date line.
- **Something new:** `new_carried` (Abner carries the cord past the third post and finds her gone) plays at `far` and
  `near`. Where she has stood at the back step for months there is no post to carry the cord past, so it is silent, and
  one line says the autumn's cords were left at her feet: by Abner when he was given the jar (`new_carried_step_abner`,
  Abner's offer `abner_carried`), by you in every other state of his offer (`new_carried_step`, the base that scene is a variant of). `new_walks_in`, with its
  grey and its cough, plays in every state (design ruling on #1147). When Abner was given the jar (`abner_carried`), the line after `new_cross` is `new_jar_back`: Ebba sets her old jar, empty, back on the wall, and the room's `wall.jar` shows it again once that scene is seen (the pick took it off the wall; no other state sees either).
  Where he did not carry (his offer `left` or `unmet`; a missed offer and one never made both stand `unmet`), `new_carried`
  steps aside for `new_carried_alone` and `new_terms_nothing` for `new_terms_nothing_alone` (#1214): you carried the cord out
  yourself, on the nights with no other work, and Abner's "nothing for the carrying" becomes "I'd have carried for you and
  taken nothing either". Both variants name those two states, the only ones besides `abner_carried` the visit can leave (it promises nothing and has no decline), so exactly one of each pair plays in every state the offer can stand in.
- **Abner's offer and his walk before light, at the step** (design rulings on #1089, 2026-12-17). Every line of his that
  names the dyke, the posts or a distance has a step version keyed `step`, its base narrowed to `far` and `near`, the
  same states otherwise: his offer's opening (`abner_early`, `abner_offers_carry`, sheepish at the step: she's only at
  your back door, and he'd like to be the one all the same) and the day 247 echoes (`echo_abner_carried`,
  `echo_abner_offer_left`), where he is at your back step instead of going past toward the dyke. His reply when you give
  him the jar, `abner_takes_jar`, is one place-neutral line at every post ("I'll have it with her before it's light").
  `abner_saw_ebba_go`, `abner_ebba_last_words`, `abner_offer_goes_left` and the wall jar are the same at every post. In the close of an ending that brings
  her home with the jar carried, `close_abner_home` (fen mud from the third post) plays at `far` and `near`, and its
  variant `close_abner_home_step` (a thumbprint of yard mud) at `step`. In an ending that leaves her out with the jar
  carried, Abner brings it back: `close_abner_away` (left on the third post) at `far` and `near`, its variant
  `close_abner_away_step` (set down by her at your back step) at `step`. In Honest prices she comes home and can never come in, so
  the jar is set down on the step beside her: `close_abner_out` (fen mud) at `far` and `near`, its variant
  `close_abner_out_step` (yard mud) at `step`, listed ahead of the home pair in the finale group so they win there and no
  other ending reads them (#1225). The entry his offer writes, `ebba_route`, is
  one place-neutral entry at every post ("He'll carry anything I make for her."). The cord coil on the back table follows any of
  the four cord scenes (`new_carried`, `new_carried_alone`, `new_carried_step`, `new_carried_step_abner`).
- **Bryony's reports at the sixth, fifth and third post** (`ebba_post_6`, `_5`, `_3`) also need `asked` on Bryony, since
  they have her walk past Ebba in the shallows, which a Bryony tied by her own asking cannot do. A Bryony who never asked
  is not tied and owes no report; the reports at the fourth, second and first post, which do not walk past her, stay
  ungated. `asked` never clears, so a lapsed asking still ties her ("Never asked, never owed").
- **One "said it" line at the step, no keyed pair** (design ruling on #1089). `nine_dusk_step` takes for granted that
  Bryony has already told you she won't cross the yard (`ebba_post_0`, "She's at your back step. I won't cross the yard
  while she's standing there."). That holds: the Nine nights ending needs Bryony's way
  finished, her trust never falls below its bond, so she is never wary after that, and her report plays on the first
  played morning after Ebba arrives at the step. A Nine nights save reached with Ebba at the step and no such report
  heard (arrival on the ending day or the day before it) is an engine corner no steered run reaches; the simulator's
  ending rule (`broken_rule`, `sim/story/endings.py`) reports it, rather than the content carrying a second text for it.
  The simulator reaches these scenes with the `posted` leaning (`sim/scenes/leanings.py`), which works the back room
  for any scene whose `when` names only the `step` reading.
- **What the silence leaves owed** at the step for Something new, the cord on the ending day, is a line the design
  session rules on (#1089); it is not filled yet.
