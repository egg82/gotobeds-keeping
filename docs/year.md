# The year

Where every patron visit and regular falls, from Candlemas (day 1, a Monday) to Martinmas (day 283) and the ending the morning after. It is the plan a
content draft fills: a visit is written for its slot here, then placed in `days.json` on the day this table gives, and
its row's beat becomes the visit's id. `app/tests/content/test_year_plan.py` holds the two in step: a visit placed in
`days.json` must have a row here, on the same day.

The story bible's Story tab sets the patrons' visits, their order and deadlines, and the fixed dates; this file only
puts them on days. Where the bible and this table differ, the bible wins and the table moves.

## How it is laid out

- **Chapters, with skips between them.** Each chapter is an arc that ends on a day with `ends_arc` and its `skip_line`;
  once the ledger is empty, the next night's dawn skips to the next chapter (`docs/decisions/days.md`, "Every played day is
  worth playing"). Inside a chapter, days with nothing open pass on their own.
- **Fixed dates use `day`; a visit tied only to the patron's last one uses `after`.** A fixed date is a feast, the
  nine nights, a weekday the visit names ("by Sunday", "Friday's cart"), or a crossing that depends on two visits
  landing together. Anything else follows its patron's previous beat with `{"after": {"beat", "days"}}`, so it moves
  when that beat moves.
- **A fork is a `when`.** A visit that comes only after an earlier result names the beat and the states it waits on,
  and is placed past that beat's due day plus the certain days (`content/when_checks.py`'s `when_too_soon`).
- **Regulars ride along.** A regular, a rumour or a sign never earns a played day; each is listed on a patron's day.
  Cobb's visit is the one exception that is not on a row: a Thursday he reaches a stage on is played that afternoon,
  wherever it falls (`docs/decisions/marsh.md`, "A stage's day is played").
  Ebba's figure has no rows either: Bryony's report of her post rides along on any played day, the first she gives followed by her saying it is your holding on that brings Ebba nearer (`ebba_gauge`), and her line at the back
  step opens every morning (`docs/decisions/marsh.md`, "Ebba comes up the causeway with the forbidden work"). Two signs have no
  row because they come when their condition first holds, whichever played day that is: Hob's milk going sour on the
  first name on Ebba's list (`hob_milk_sours`) and Bryony, Hob and Amos each coming in by the front once Ebba stands at
  the back step (`bryony_comes_by_front`, `hob_comes_by_front`, `amos_comes_by_front`, on their first visit after). Three more ride on the
  years spent: Bryony's grey hair from 3 years (`bryony_grey_hair`), Hob's from 7 (`hob_looks_old`) and Wilf's from 12
  (`wilf_gone_old`), each on that regular's first visit after. Once an ending is
  fixed, the window draws her where that ending's scenes put her from the day they do (the endings content's `figures`), and on the marsh walk's dawn the window draws the shopkeeper's own figure and Ebba's side by side at the third post, she having come to her nearest holder.
- **The workings arrive in the bible's order**: keeping (Wat, day 9), releasing (Abner, day 33), forgetting (Lettice,
  day 44), calling back (Wat's offer, summer). A releasing after Abner's guided First is one action on the ring's screen unless the solver finds
  two winning charm sets (`docs/decisions/teaching.md`, "Minigames teach by trying, not by text").
- **Every day the carter comes is played, so no stretch between played days runs past a week before the ending day.**
  Each Tuesday and Friday from day 2 is an anchor day with one ordinary customer (day 61, Good Friday, has two: it is the one plain anchor day in Ivy's Easter window, and the second customer is her second chance to be drawn for the feast news); the table lists the anchor days that
  carry a week's echo, one of a pair keyed on how a recent visit ended, before the customer (`docs/decisions/days.md`,
  "Every played day is worth playing").
- **Ordinary customers have no rows.** Each played morning before the ending day writes how many come after its beats
  (`customers` in `days.json`): one on days 1 and 2 and on every anchor day the story does not fill (day 61 has two, so Ivy's Easter line can be said), else three, fewer on a day whose own beats bring most of the regulars they are drawn from. Who comes is the seed's (`docs/decisions/counter.md`, "The front room's ordinary
  customers").
- **The nine nights are ordinary nights in this year.** They close the back room only in the "Nine nights" ending,
  which plays at the next year's nine nights (the table's last section); once an ending is fixed nothing falls due
  (`docs/decisions/endings.md`, "Once an ending is fixed, play is its own scenes"), so the loader's check of deadlines leaves that
  closure out.
- **The walk into the marsh has no row.** It is the dawn after the night a working brings the years spent to 45, on
  any day before the ending day, and that morning holds its scenes alone (`marsh_dawn`, the colouring, `marsh_figure`,
  and `marsh_list` when Ebba's list holds names); after it nothing comes again.
- **Offers key on trust bands through `when`**, never on a trust number, and on whether the patron has asked for a keeping (a `when` on `asked`, listed beside the band).

"Night work" says what a visit asks of the back room: a keeping, release, forgetting or calling back takes a night, and
a release also spends sleep, and a played next morning with it. "Counter" means the real problem is met at the front counter. "Fills it" is the
issue that writes the slot.

## The table

### Week one: days 1 to 7 (built)

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 1 | Mon 2 Feb, Candlemas | Bryony 1: `bryony_gran_tired`; Wilf's eels, `wilf_eels`; once the tea label is read, you go round Ebba's chair to reach the stove (a riding scene, so no row of its own) | 12 | counter | day | built |
| 2 | Tue 3 Feb | Josiah's cart, `josiah_cart`, bringing the salt in the morning, when the eels can be salted, and settling on Go on (the bottles go to his cart if there are any); Wilf's eel dare. In the afternoon the cart's two lots, a bag of salt and a bottle of spirits, each bought with one remedy or plant (the lots file; the cart does not hold this afternoon) | | | day | built |
| 4 | Thu 5 Feb | Bryony 2: `bryony_tom_cough`. In the afternoon Cobb is introduced on his first Thursday (`cobb_introduced`) | 3 | counter | day | built |
| 7 | Sun 8 Feb | The walk to the third post, then Bryony sees you home (`bryony_says_we` close, `bryony_sees_you_home` otherwise), with no customers. Ends the arc | | | day | built |

With "Introduce the shop" on, day 1's morning brings the notes on the wall and the slot passing on End, its
afternoon the grimoire, its night the wait for the cart after Wilf goes. Day 2's morning brings the salt eels' step at the
mortar once Josiah has gone, the morning the salt comes and the shop can make them, and its night the calendar; the
window and End come at later quiet moments (the diligent run's order). The shelves' step comes on the first tap on a jar,
on any day, and not at a quiet moment after that. The back room's door comes at the first night
with work there to do, and its early tap says nothing waits there yet (`docs/decisions/teaching.md`, "Every mechanic is pointed
at once, the first time it is needed").

### Lent: days 9 to 42

Wat and Lettice open their arcs, Gran is kept or not, and everything builds toward the nine nights.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 9 | Tue 10 Feb | Wat 1: `wat_kit_renewal`, whose grid shows Kit's ring beside "The knot's tight" (tight till Michaelmas; the ring hangs only as he leaves). Bryony's gossip, `bryony_jory_gossip`: Jory went into the marsh on Lettice's wedding night. Nan in for her linctus and her opinions, `nan_in_for_linctus`. In the afternoon Wilf brings his mother's step bottle (`wilf_bottle`): the guided First of the everyday bottles, his own water and honey in the brown crock, made up at the counter for an hour. Just before it, if Wilf was let go with his eels on day 1, his cut hands are wrapped in rag (`echo_wilf_eels_left`) | 4 | keeping | day | built |
| 16 | Tue 17 Feb | Lettice 1, `lettice_dream`: stop the dream before the anniversary; really guilt, the door. Ebba's label on her sleep tea. Hob's sweet churn, `hob_sweet_churn`, when Kit's ring was renewed. If Bryony is wary, her basket is left on the step and she doesn't come in (`bryony_basket_on_step`). If Wat was told what Kit wants on day 9, Hob says Kit talked till dark by the mare (`echo_hob_kit_talking`). If her day-1 visit lapsed unserved, Bryony says she is still lying awake (`echo_bryony_tea_never_came`) | 5 | counter | day | built |
| 19 | Fri 20 Feb | In the afternoon Wilf limps in after the ice for his mother's sprain thread (`wilf_knot`): the guided First of the daylight knots, tied on an open thread, nine knots round his ankle, at the counter for an hour. Two days before Gran's keeping, so the open thread comes first and the closed ring is what the night adds | 4 | counter | after the walk, 12 | built |
| 23 | Tue 24 Feb | Bryony 3: `bryony_keep_gran` | 7 | keeping | after the walk, 16 | built |
| 25 | Thu 26 Feb | Cobb calls first and declines the cup (`cobb_call_saltcote`) | | | | built |
| 26 | Fri 27 Feb | Lettice 2: Jory's coat, which burns only if she said what she did (`lettice_coat` if she confessed on day 16, else `lettice_coat_held`). If she confessed to Ebba's label, she has paid for the jar first (`echo_lettice_label`) | 4 | counter | after Lettice 1, 10 | built |
| 30 | Tue 3 Mar | Lettice 3: `lettice_son_walks`, her son sleepwalking toward the causeway; really he is awake and going to the man in the reeds by the second post. Due by Sunday. Sleep tea, the request, owes a remedy (handed over as she is served when the shop has it, else made for her and she calls back for it), so its lapse is the first that can leave her wary. Then Josiah, in off the cart with a cough from the river fog (`josiah_fog_cough`, a regular's diagnosis, due Friday's cart): Ebba's book has honey and hot water for a cough and nothing for this one, so the fog syrup is the shopkeeper's own recipe, known from this morning, and handing it over (he calls back for it before he takes the cart out) earns the player's name, said once by Josiah in passing. Turned down, he is hoarse on Friday, day 40. In the afternoon Hob's butter won't come (`hob_bottle`): an everyday bottle for the dairy step, whose teach is the bent pins | 5; 3 | counter | day | built |
| 33 | Fri 6 Mar | If Lettice said what she did at the held-coat visit (not at her dream visit), the coat that would not burn then burns on the stove, so no confession reaches the ending with the coat unburnt, and her name goes on Ebba's list (`lettice_coat_burns_late`). If Lettice is close, she passes on the gossip that Abner sat in her snug while Maud stood outside, and asks you to supper on the house (`lettice_passes_gossip`); and at the start of that night, if she did, the shop says you went down to the Bells for supper on the house (`bells_supper`, a night scene keyed on that one). Abner 1: `abner_maud_sleep`, make Maud sleep before his Coldhythe job; really a release, the first. Its preview says it sleeps through the next morning. Nan for her linctus: at the back step with her knees quiet (`nan_back_step_knees`, when Bryony 3 kept), or in at the counter, sitting down first (`nan_in_sitting`, otherwise). After the coat burned, a peg is free in the back bar (`echo_coat_peg`), or she burned it at home (`echo_coat_home`). If the held coat would not burn or dry, or the visit lapsed, Lettice says to leave it on the rail (`echo_coat_on_rail`, `echo_coat_on_rail_none`), after Abner's visit | 4 | release | day | built |
| 36 | Mon 9 Mar | The ninth shutters (`ninth_shutters`): the one clear morning in the fog, three years to the morning Ebba walked out. You stand holding the last shutter with Ebba in the window; Amos's handbell sounds at the church door and nobody comes out. A quiet day: two ordinary customers and nothing rides along | | | after the walk, 29 | built |
| 37 | Tue 10 Mar | Bryony's friend, `bryony_friend_awake`, when her day-1 visit was answered with the tonic or the cordial (her day-1 visit is the guided First, so it is never turned down and no echo or second chance stands in for a decline): she asks for something for a friend who can't sleep, and the friend is her. Telling her so is her real problem met. Turned down, she answers it on day 41. On the Friday before, Josiah's cart went past with Josiah scarfed to the eyes and coughing less, if he took the honey (`echo_josiah_friday_cart`). | 3 | counter | day | built |
| 40 | Fri 13 Mar | Josiah's echo if his cough was turned down, `echo_josiah_fog_cough`. Wat 2: `wat_sedge_rings`, Mother Sedge's three rings, off Friday's cart, one kept for the wrong reason. One falls due in 2 days and the other two on the same night in 6: the ferryman's on day 42 (Sun 15 Mar), the almswoman's and the miller's girl's on day 46 (Thu 19 Mar). Each hangs slack for one night and gives way as the next day begins (days 43 and 47); each is renewed from the wall in one tap, no threading. The case's buttons say what each way costs: giving a ring way is free and lapses on its day, releasing takes a night and the next morning and is owed by day 43, and the first time a line says so. Day 46 holds two renewals and one night, so one of the pair gives way unless the player stays up; the almswoman's is in the pair because hers is the ring kept for the wrong reason. Day 46 is one of the nine nights, which are open in this year. Wilf's eels dead, the week after the first release (`wilf_eels_dead`, when Abner 1 released; else `wilf_eels_still`). A wary Wat offers one horse chestnut for his terms, not two; a wary Bryony leaves her basket and goes (`bryony_basket_left`). If Wat said he'd renew Kit's ring only if Kit asked, Kit said no (`echo_kit_to_ask`). If Kit's ring was not due, Wat has chalked the day on the stable door (`echo_kit_not_due`) | 3 (a release); rings 43, 47, 47 | up to three keepings | day | built |
| 44 | Tue 17 Mar | Bryony's echo if her friend who can't sleep was turned down, `echo_bryony_friend_awake`. Lettice 4: `lettice_forget`, make her forget her brother before her son's birthday at Lady Day: the forgetting's guided First, whose burn is her visit's result. Her terms: two bottles of spirits from her cellar, something she has heard, or nothing. Her gossip about Cobb's April count, `lettice_cobb_gossip`, unless she is wary. Bryony's sleep, as day 37 answered it (`echo_friend_told_sleep`, `echo_friend_kept`); Lettice took the black ribbon down, if she was asked about it (`echo_ribbon_down`). Wat stops in on his way back from Coldhythe if the ferryman's ring gave way (`echo_sedge_ferry_gone`). If Bryony's friend still could not sleep, she says so (`echo_friend_again`, `echo_friend_unslept`) | 7 | forgetting | day | built |

### Lady Day to Easter: days 43 to 66

The nine nights before Lady Day (16 to 24 March) are worked like any others this year.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 46 | Thu 19 Mar | Cobb's call, `cobb_call_column`. Bryony's second chance at Tom, `bryony_tom_again`, eight days before the wedding, when Bryony 2 lapsed or was given settling drops (never after a decline): the same trouble in a new case, her cake ordered and her feet unable to find the church gate. Telling her straight is a second way to Everyone else is all right's fate for her, and on day 54 she says she called the wedding off just as Bryony 2's real problem does. In the afternoon Tom brings a bottle for the new door of the staithe cottage (`tom_bottle`), whose teach is the shaving off the door; Bryony would give no hair. In the morning Lettice's boy is echoed by what day 30 gave him: the tea he sleeps on (`echo_boy_tea`), the myrtle he walks under (`echo_boy_myrtle`), or the night she followed him (`echo_boy_awake`), or what he told her when she asked (`echo_boy_asked`). If the boy's walking went unanswered, Lettice is still sitting up for him (`echo_boy_still_walks`) | 4 | counter | day | built |
| 51 | Tue 24 Mar | An anchor day with one customer. If the miller's girl's ring gave way, Wat comes in with flour dust on his sleeve and says she died on Friday night (`echo_sedge_girl_gone`) | 1 | counter | day | built |
| 52 | Wed 25 Mar, Lady Day | Bryony's wedding day: she marries Tom, or doesn't (when on Bryony 2's result). Lettice's son's birthday | | | day | #91, #76 |
| 54 | Fri 27 Mar | In the afternoon, on every route, Wilf comes in with a fever and a cloth of herbs, first in the slot (`wilf_smoke`): the guided First of the daylight smokes, a bundle of sage, rosemary and rue bound at the counter for the serve hour, that his mother may light it in his room. Then Tom passes with the key to Lettice's cottage (`tom_lady_day`); he joins the pool from the next played day. `jory_knocks`: Jory knocks at the inn, eleven years drunk, and Lettice doesn't know him; before it she answers what her forgetting cost without remembering what it was for (`lettice_terms_suppers`, `lettice_terms_carters`, `lettice_terms_nothing`, keyed on her terms); sober him by Sunday so Josiah can take him to Coldhythe (when Lettice 4 was forgotten). It is counter work, not a calling back: the forgetting let him go. A wary Lettice tells of Cobb's count only now (`lettice_cobb_late`). Bryony brings the basket; if she was told to say no herself (Bryony 2's real problem, or the second chance on day 46), she says she called the wedding off on Lady Day, and her name goes on Ebba's list (`bryony_called_it_off`, keyed on her fate); if she turned the second chance down she says she was married on Wednesday (`echo_bryony_tom_again`). A marriage nobody else tells is told here, one scene per route and none writing a fate entry: the settling drops taken on day 46 (`bryony_married_settled`), the first cough declined (`bryony_married_declined`), neither offered (`bryony_married_none`). If Tom was given the cough, the wedding is put off instead (`echo_tom_cough` for day 4's, `echo_tom_cough_late` for day 46's). If Lettice 4 was let go or lapsed, she still remembers her brother at the boy's birthday (`echo_lettice_remembers`). Ends the arc In the morning, if the yarrow went on his thumb on day 47, Wilf holds it up, clean (`echo_wilf_thumb_clean`). If the almswoman's ring gave way, Wat says she has taken to her bed (`echo_alms_ring_down`) | 2 | counter | day | built; Bryony's basket #91 |
| 58 | Tue 31 Mar | Wat's second chance for Mother Sedge's rings, `wat_almswoman_chest`, when his day-40 visit lapsed (never after a decline): the almswoman hasn't left her bed in a fortnight, and Wat asks for something for her chest; her nephew is what she is waiting on. First, if the stranger was given the sleep tea on day 54, Josiah says he took him up to Coldhythe sober (`echo_jory_kept`). If Bryony told Gran first, Gran is speaking to her again (`echo_gran_first`, `echo_gran_first_late`). If the stranger was walked or warmed or left to knock, Josiah tells how he rode (`echo_jory_drunk`) | 3 | counter | day | built |
| 61 | Fri 3 Apr | An anchor day with two ordinary customers, not one: Good Friday is the one plain anchor day in Ivy's Easter window (days 58 to 63; day 58 is a story day), so the second customer is her second chance to be drawn and say the feast news. If Wat fetched the almswoman's nephew, Josiah's cart goes past with Wat on the seat (`echo_wat_nephew_cart`) | | | day | #828 |
| 65 | Tue 7 Apr | Wat's echo if the almswoman's chest was turned down, `echo_wat_almswoman_chest`. Wat's second chance for Kit's ring, `wat_kit_supper`, when his day-10 visit lapsed (never after a decline): Kit has not eaten in two years and talks about when he's grown. A kept boy isn't hungry; Kit wants the keeping stopped, as he asked at Christmas, and telling Wat so ends with him saying he'll ask Kit properly. First, the almswoman: her nephew came for ten minutes (`echo_nephew_fetched`), or Wat sat with her himself (`echo_sat_with_her`). If the almswoman's chest was answered or left, Wat says she still lies listening for the door (`echo_alms_still_waiting`) | 3 | counter | day | built |
| 68 | Fri 10 Apr | An anchor day with one customer. If the yarrow went on Wilf's thumb after day 54, so the day-54 echo never came, he holds it up, clean (`echo_wilf_thumb_clean_late`, the same line) | 1 | counter | day | #875 |

### Easter to the May fair: days 71 to 89

Gran's fork, Wat's question about Kit, and the fair.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 72 | Tue 14 Apr | Wat's echo if Kit's supper was turned down, `echo_wat_kit_supper`. Bryony 4, not kept: `bryony_keep_cottage`, Gran has died; keep the cottage as she left it through the funeral (when Bryony 3 not kept). Asking for it ties Bryony. If Kit's supper was answered or left, Wat tells of the plate (`echo_kit_plate`), and of asking Kit again (`echo_kit_asked_again`) | 2 | keeping | day | built |
| 75 | Fri 17 Apr | If the cottage's ring held Gran's latch too, Bryony found the bolt on Gran's door won't go across, `echo_cottage_latch` (docs/decisions/workings.md, "A working may win with a side effect"). Bryony lets go of the cottage, `bryony_lets_cottage_go` (when it was kept); when it was let go or lapsed, the neighbours have tidied Gran's things (`echo_bryony_cottage_unkept`). In the afternoon Agnes, Nan's daughter, walks up the causeway the day after the funeral, `agnes_walks_home` (when Bryony 3 not kept) | | | after Bryony 4, 3 | built |
| 79 | Tue 21 Apr | Bryony 4, kept: `nan_undo_gran`, Gran at the back step asking for it undone before the May fair (when Bryony 3 kept). Done, it meets Bryony's real problem and raises her trust. In the afternoon Wilf asks to forget Agnes on the causeway, a regular's forgetting (`wilf_forget`, when Lettice 4 was forgotten and Agnes walked home on day 75): the first bundle with a wish, his first eel; declining him is the gentle answer | 9; 6 | release; forgetting | day | built |
| 81 | Thu 23 Apr | Cobb's call, `cobb_call_commissioners`. Wat 3: `wat_kit_grow`, something to let Kit grow while kept; really only a release of Kit's whole keeping, once Wat has asked him. Before it, Wat answers what he paid for Mother Sedge's ring (`wat_rings_chestnuts`, `wat_rings_spirits`, `wat_rings_nothing`, when one was released). Cobb's April count of the Saltcote children: forty-one if Bryony 3 kept Gran, else forty, on this day's plaque | 5 | release | day | built |
| 89 | Fri 1 May, May Day | The May fair: Kit growing, in new boots too big for him (`kit_fair_growing`, when Wat 3 released him), or as he was (`kit_fair_as_was`, otherwise), and Wat answering what he paid for it (`wat_fair_chestnuts`, `wat_fair_spirits`, `wat_fair_nothing`), Gran there or not. When Wat 3 lapsed or was answered with a remedy (never after a decline), Wat comes in from the fair and asks again (`wat_kit_again`, unannounced, Wat 3's make-up): he knows now nothing lets Kit grow while he's kept, and will ask Kit properly; releasing Kit whole then is the second way to Wat's fate in Everyone else is all right. If Gran was released, Bryony says she knows (`bryony_knows_gran_freed`). Bryony's offer, if she is close: Ebba's way to the sundew if she never asked (`bryony_offers_sundew`), else she asks to be kept at seventeen before her birthday on day 99 (`bryony_asks_seventeen`, an ask visit the calendar never lists; she is the asker, and pays her terms). Wilf's forgetting is echoed if he was turned down (`echo_wilf_forget`) and, if burnt, answered by the eel he kept or lost (`wilf_forgot_kept`, `wilf_forgot_lost`). In the afternoon Josiah wants a bottle under the stable step at Coldhythe so the old horse lasts to Martinmas (`josiah_bottle`): the chestnut his sister suggests is the trap. Ends the arc. If Gran's undoing was left or lapsed, Bryony says Gran has gone round the fair twice (`echo_gran_fair_kept`). If Wilf's forgetting was left or lapsed, he watched Agnes at the fair's edge (`echo_wilf_forget_lapsed`) | 9 (her keeping) | keeping | day | built |

### Summer: days 97 to 215

The long quiet: Abner's slow work, the offers, and the calling back taught and used.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 96 | Fri 8 May | An anchor day: the week's echo (`echo_break_97a` or `echo_break_97b`), then one ordinary customer | | | day | #768 |
| 107 | Tue 19 May | An anchor day: the week's echo (`echo_break_105a` or `echo_break_105b`), then one ordinary customer | | | day | #768 |
| 114 | Tue 26 May | An anchor day: the week's echo (`echo_break_113a` or `echo_break_113b`), then one ordinary customer | | | day | #768 |
| 121 | Tue 2 Jun | Wat answers what he paid for the make-up's release (`wat_again_chestnuts`, `wat_again_spirits`, `wat_again_nothing`). Lettice's offer, `lettice_offers_cups`, if she is close: the two cups, where you are the one who forgets, an unannounced ask with two picks. Saying you'll drink from the second cup finishes her way's page and is paid at the ending; giving the cups back closes it. If she isn't close today, the cups wait for the first played day through day 275 on which she is (her bundle on day 247 is the next thing that can make her so). Letting her go unanswered leaves the asking to day 149. Ivy Pask can't picture her husband's face, `ivy_cant_picture`, when Lettice 4 was forgotten. Bryony brings the basket and answers her keeping at seventeen: still seventeen, with what she paid (`bryony_seventeen_sundew`, `bryony_seventeen_nothing`, when it was threaded), eighteen after all (`bryony_eighteen_anyway`, when she was let go unanswered), hurt at a broken promise (`bryony_seventeen_broken`, when it was promised and lapsed), or its echo. In the afternoon Wilf brings seven warts from the lode for a wart thread (`wilf_warts`), whose new idea is a second charm that frees; two customers in the morning, since Wilf is the day's own | 5 | knot | day | built |
| 124 | Fri 5 Jun | A wary Abner knocks and waits on the step to be called in (`abner_knocks_first`). Abner 2: `abner_maud_yesterday`, let Maud remember one day of theirs by their anniversary, Friday 12 June; sage fails, and Ebba's page on Maud says a keeping lets out like a hem: really a partial release, of the twelfth. Abner's terms on it, as on each of his releasings. In the afternoon Ivy Pask asks to forget the months her husband was kept and his last night (`ivy_forget`, when Lettice 4 was forgotten and her day-120 sign was seen): the wedding day stays, and she would rather keep his face | 7; 10 | release; forgetting | day | built |
| 135 | Tue 16 Jun | An anchor day: the week's echo (`echo_break_133a` or `echo_break_133b`), then one ordinary customer | | | day | #768 |
| 142 | Tue 23 Jun | An anchor day: the week's echo (`echo_break_141a` or `echo_break_141b`), then one ordinary customer | | | day | #768 |
| 149 | Tue 30 Jun | An anchor day: the week's echo (`echo_break_149a` or `echo_break_149b`), then the day's ordinary customers | | | day | #768 |
| 149 | Tue 30 Jun | Wat's offer, if he trusts you (`wat_teaches_calling`, trust close): he teaches the calling back, its guided First on his drowned mare's browband; it falls due on day 153 and, lapsed, stays on the night listing through the night of day 159. Otherwise Josiah says Wat is teaching someone in Coldhythe (`josiah_wat_coldhythe`, trust wary or even), and Wat offers again on day 247 if his trust is close by then. Ivy's forgetting is echoed if she was turned down (`echo_ivy_forget`) and, if burnt, answered by the face she kept or lost (`ivy_forgot_kept`, `ivy_forgot_lost`). In the afternoon Hob, on the hay with a sprained wrist, wants a thread with nine knots (`hob_knot`), whose new idea is the lead shot. Lettice asks once more about the two cups (`lettice_cups_again`, unannounced, trust close) if on day 121 she went unanswered; a second silence is final, as giving them back is. Two customers in the morning, since Hob is the day's own | 3; 5 | calling back; knot | day | built |
| 152 | Fri 3 Jul | An anchor day with one customer. If Amos told of the bees, a pot of his honey is on your step, with a dock leaf tied over the top (`echo_amos_honey_pot`) | 1 | counter | day | built |
| 159 | Fri 10 Jul | An anchor day: the week's echo (`echo_break_158a` or `echo_break_158b`), then one ordinary customer | | | day | #768 |
| 163 | Tue 14 Jul | A regular's calling back: Hob's collie Moss, gone into the fen after a heifer (`hob_moss`, when Wat's First was sealed, on time or late). The first fen calling, so its bottle teaches the sundew. In the afternoon Bryony stops by from the reed beds (`bryony_reed_cuts`, on the same condition), so the sundew can be asked of her and arrives by day 164 | 4 | calling back | after Wat's offer, 14 | built |
| 166 | Fri 17 Jul | An anchor day with one customer. If Wat's late teaching lapsed, he comes in to take his jug and honey back and leaves the empty bottle (`echo_browband_lapsed`) | | | day | #760 |
| 170 | Tue 21 Jul | An anchor day: the week's echo (`echo_break_170a` or `echo_break_170b`), then one ordinary customer | | | day | #768 |
| 177 | Tue 28 Jul | Abner 3: `abner_maud_years`, one grey hair, one new opinion: a partial release of her years. Due by Lammas. Before it, the sage did nothing (`abner_sage_failed`, when Abner 2 got the sage) or Maud asks how he got the gate's latch straight (`abner_maud_remembers`, when the twelfth was released), and Abner answers what he paid for it (`abner_yesterday_sundew`, `abner_yesterday_salt`, `abner_yesterday_nothing`). A wary Abner hangs about outside first (`abner_lingers_outside`); a close one rethatches the roof in the afternoon (`abner_rethatches`). Tom Reeder, whom Bryony turned down herself, asks to forget her (`tom_forget`, when Lettice 4 was forgotten and Bryony said on day 54 that she called the wedding off, by either route where she tells him no herself): the day she said no, the May fair they had planned and the wedding coat go, his reed beds stay, and he would rather keep the summer they were fifteen. A kind, sad ask that lands on Everyone else is all right by design, since a forgetting spoils that ending. It is due in ten days. Its cheapest burn takes three memories and only two recipes are offered by day 177 on any route, but the angelica draught comes on day 185, inside the ten days, so the player makes it and burns it that night or on 186 (the affordability check passes it). In the afternoon Mr Cobb, on a private matter, brings Mrs Cobb's request for a bottle against the damp (`cobb_bottle`). If Bryony's reed cuts went unsalved, she shows the scars (`echo_bryony_reeds_left`). Lettice's two cups stand on your shelf if you said you'd drink (`echo_cups_kept`), or there is a gap where they would have stood (`echo_cups_returned`) | 4; 10 | release; forgetting | day | built |
| 184 | Tue 4 Aug | An anchor day: the week's echo (`echo_break_184a` or `echo_break_184b`), then the day's ordinary customers | | | day | #768 |
| 184 | Tue 4 Aug | Abner can't get the words out: Maud is cross about the gate, and her dropsy is back, an ordinary diagnosis and an angelica draught, the recipe known from this morning in the shopkeeper's own hand: Ebba never treated it, and handing it over earns the player's name when Josiah's fog syrup never did (`abner_maud_dropsy`, when Abner 3 released), after Abner answers what he paid for her years (`abner_years_sundew`, `abner_years_salt`, `abner_years_nothing`). Ivy Pask's calling back: the wedding ring she threw off the landing stage on the night of her husband's funeral (`ivy_ring`, when Wat's First was sealed on day 149 or called late), whose bottle teaches narrowing. In the afternoon, when Agnes has come home, she brings her first wart for a thread the way her mam ties them (`agnes_wart`). Then Abner, if he was warned about her dropsy, says he has moved their bed downstairs (`echo_abner_bed`) | 3; 4; 6 | counter; calling back | after Abner 3, 7 | built |
| 194 | Fri 14 Aug | An anchor day: the week's echo (`echo_break_193a` or `echo_break_193b`), then one ordinary customer | | | day | #768 |
| 198 | Tue 18 Aug | An anchor day with one customer. Agnes tied the wart at Abel's or left it, and shows her hand (`echo_agnes_wart_tied`, `echo_agnes_wart_left`) | | | day | #760 |
| 201 | Fri 21 Aug | An anchor day: the week's echo (`echo_break_201a` or `echo_break_201b`), then one ordinary customer | | | day | #768 |
| 208 | Fri 28 Aug | An anchor day: the week's echo (`echo_break_209a` or `echo_break_209b`), then one ordinary customer | | | day | #768 |
| 215 | Fri 4 Sep | Abner asks again for her years, if Abner 3 was missed or answered wrongly (`abner_years_again`, unannounced, never after a refusal): the same partial release, a month late, so a missed one is still made up. Abner's offer, if he trusts you (`abner_offer`, trust close): Ebba's route, her last words to him as she passed ("The last line on my list is for the one I kept"), which he passes on and the grimoire writes down, and he'll carry your work out to her. It is an ask with one pick: give him a jar of chest linctus for her there and then, which the endings read, or let him go; either way his way's page is finished. Otherwise Hob says he follows Maud out each morning (`hob_follows_abner`, trust wary or even). Amos's pear (`amos_pear`), and what Ebba meant by her list. Tom's forgetting is echoed if he was turned down, gently (`echo_tom_forget`) and, if burnt, answered by the summer he kept or lost (`tom_forgot_kept`, `tom_forgot_lost`). In the afternoon, Amos's calling back: the church bell, which fell from the tower into the mere in a flood years ago and has left the church without a voice (`amos_bell`, on the same condition as Ivy's ring), whose bottle teaches the mirror. Later that afternoon Ivy's hens are off lay, moulting, and she fears they were overlooked (`ivy_bottle`): an everyday bottle for the hen-house step. In the morning the angelica is echoed, handed over (`echo_abner_dropsy_kept`) or lapsed (`echo_abner_dropsy_lapsed`), and Ivy leaves her called-back ring on the sill (`echo_ivy_ring_kept`). Ends the arc. If Abner's dropsy was answered wrongly, he says so (`echo_abner_dropsy_wrong`); Tom's forgetting left or lapsed (`echo_tom_forget_lapsed`); Ivy's ring left or lapsed (`echo_ivy_ring_lapsed`) | 4 | calling back | day | built |

### Autumn: days 223 to 284

Kit's ring falls due at Michaelmas (29 September, day 240) on the wall, not as a visit.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 222 | Fri 11 Sep | An anchor day: the week's echo (`echo_break_223a` or `echo_break_223b`), then one ordinary customer | | | day | #768 |
| 233 | Tue 22 Sep | An anchor day: the week's echo (`echo_break_231a` or `echo_break_231b`), then one ordinary customer | | | day | #768 |
| 240 | Tue 29 Sep | An anchor day: the week's echo (`echo_break_239a` or `echo_break_239b`), then one ordinary customer | | | day | #768 |
| 247 | Tue 6 Oct | Wat 4: `wat_kit_cough`, Kit coughing again since Michaelmas (when Wat 3 did not release him): Saltcote on Friday's cart, recorded as the visit's result for the endings, or an easy end, sleep tea made to ease Kit and Wat letting go as it is handed over: as he is served when the shop has it, else when he calls back for it in the afternoon. That afternoon, Wat's second chance at teaching (`wat_teaches_again`, unannounced), when his trust is close now (his call-back can bring it there) and the day-150 offer was never taken or turned down: the same guided First on the browband, due on day 249 and, lapsed, on the night listing through the night of day 255. Then Hob asks to forget Moss (`hob_forget`, when Moss was called back and Lettice 4 was forgotten): Moss on the step now, the day in the fen after the heifer and Moss in the yard go, his herd and his churn stay, and he would rather keep Moss as a pup. Hob is Moss's only holder, so the burn lets him go of her keeping and she goes back to the water. First in the afternoon, Lettice brings herbs for the sickroom of Josiah, down on Friday's cart with a fever (`lettice_smoke`): an unguided smoke, four herbs with bog myrtle among them, bound at the counter for the serve hour. If that brings her trust to close and she has not yet offered her two cups, she offers them after it (her day-120 offer, waiting). In the morning, if the bell was called back, Amos counts its strokes (`echo_amos_bell_kept`). If Abner offered to carry your work out, he goes past toward the dyke before it is light, with the jar you gave him (`echo_abner_carried`) or with his hands in his pockets (`echo_abner_offer_left`). If Amos's bell was left in the mere, he rang the handbell (`echo_amos_bell_lapsed`) | 4; 3; 10 | counter; calling back; forgetting | day | built
| 254 | Tue 13 Oct | An anchor day: the week's echo (`echo_break_254a` or `echo_break_254b`). In the afternoon, first in the slot, Amos comes across the street with a bundle of herbs, ill with the ague since Michaelmas, on his well day (`amos_smoke`): an unguided smoke, sage, rosemary and angelica to burn and a sprig of bog myrtle that must not catch, bound at the counter for the serve hour. It is the third smoke, seven days after the Bells' on day 247 | | counter | day | built; #744 |
| 261 | Tue 20 Oct | Josiah's calling back, on a cart day: his late wife's shawl, taken into the fen by the wind (`josiah_shawl`, when Wat's First was sealed, on day 149 or at the late teaching on day 247). His opening carries the Coldhythe saying for a woman gone grey too young. It comes back kept, and nothing kept leaves the fen, so he leaves it at the Five Bells rather than take it home to Coldhythe. In the afternoon Bryony stops by from the fen edge (`bryony_fen_edge`, on the same condition), so the sundew can be asked of her and arrives by day 263. Amos breaks the street's silence (`amos_street_knew_told` or `amos_street_knew_untold` by whether Abner's offer was seen, `amos_street_knew_58s` as well when Ebba's column of 58s was found), and when he has gone you turn Ebba's chair to face the wall (`amos_street_knew_chair`); every route still running on day 261 hears it. Kit is echoed by Wat's choice on day 247: Josiah carried him to Saltcote (`echo_kit_saltcote`, after the shawl), or in the afternoon Amos dug his grave (`echo_kit_easy_end`) or counts his cough (`echo_kit_linctus`). That afternoon Wat, if the late teaching was let go, wants liniment and no bottle (`echo_wat_browband_left`), and Lettice, if her smoke was let go, smoked the room herself (`echo_lettice_smoke_left`). In the morning Wat tells you about the mare, if Kit's last nights were left awake (`echo_kit_awake_end`). Amos's smoke from day 254 is echoed in the morning (`echo_amos_smoke`, or `echo_amos_smoke_left` if he lit it as it was) | 4 | calling back | day | built |
| 264 | Fri 23 Oct | An anchor day with one customer. If Wat never decided about Kit's cough, Hob says Wat sat up with him (`echo_kit_cough_undecided`) | | | day | #760 |
| 268 | Tue 27 Oct | An anchor day: the week's echo (`echo_break_269a` or `echo_break_269b`, each with one cough of Ivy's). In the afternoon, first in the slot, Ivy comes in with her shawl over her mouth and a bundle of herbs, feverish as the fog comes back (`ivy_smoke`): an unguided smoke, sage, rosemary and dry bog myrtle to burn and a green sprig of bog myrtle that must not catch, bound at the counter for the serve hour. It is the fourth smoke, three weeks after the Bells' on day 247 | | counter | day | built; #744 |
| 271 | Fri 30 Oct | An ordinary day; Ivy's smoke from day 268 is echoed in the morning (`echo_ivy_smoke`, or `echo_ivy_smoke_left` if she lit it as it was), then one ordinary customer | | | day | #744 |
| 275 | Tue 3 Nov | Abner 4: let Maud keep changing for good, the whole release, or leave her ring as it hangs, a dilemma where both answers are right (`abner_maud_changing`, when Abner 3 released), or give her back to the water, Abner letting go at the counter (`abner_maud_water`, otherwise). Due by Martinmas. No visit of his follows the whole release, so its terms are answered by the endings (#107, #111). In the afternoon Bryony brings Gran's scarf half-finished (`bryony_brings_scarf`, when Bryony 3 not kept). Hob's forgetting is echoed if he was turned down (`echo_hob_forget`) and, if burnt, answered by the pup he kept or lost (`hob_forgot_kept`, `hob_forgot_lost`). First in the afternoon Abner's morning is echoed, one scene for each way it went: the whole release promised (`echo_abner_whole_promised`), Maud walked past the window on the way to the water (`echo_abner_let_go`), turned down at the counter (`echo_abner_changing_no_early`, `echo_abner_water_no_early`; the decline echoes proper come on day 284), more angelica (`echo_abner_more_angelica`), the ring left as it hangs (`echo_abner_leave_ring`, when his dilemma was answered by leaving it), a tonic or sleep tea again (`echo_abner_tonic_again`, `echo_abner_tea_again`). Bryony's wrists went unsalved (`echo_bryony_fen_left`). If Abner was to say goodbye at the gate, he goes past with an oil can for it (`echo_abner_gate`). If Josiah's shawl was left, he still looks for it from the cart seat (`echo_josiah_shawl_lapsed`) | 7 | release, or counter | day | built |
| 284 | Thu 12 Nov | Cobb's call, `cobb_call_forty` if Gran was not kept, else `cobb_call_short_weight`. The ending is decided (the endings content's day), the first morning after Abner's last visit is due. His last offers, if turned down, are echoed first (`echo_abner_maud_changing`, `echo_abner_maud_water`). The shop's last morning, when it is reached: `shop_last_morning`, one of `shop_few`, `shop_some` or `shop_many` by promises kept, `shop_kit_saltcote` if Kit went to Saltcote, `shop_new_label` (which keeps "Chest linctus" as a label in the shopkeeper's hand beside Ebba's blank ones, on the counter's label row). "Honest prices" calls Ebba back that dusk: Wat brings the bottle and she comes up the causeway to the back step, still kept (`honest_calling`, afternoon). "Something new" plays that dusk too: Abner back from the third post with the cord because she wasn't there (`new_carried`), Ebba walking in at the back door ageing again (`new_walks_in`) and cross about the back room (`new_cross`), Maud's fate in every colouring (`new_maud_changing`, `new_maud_grey`, `new_maud_same`, `new_maud_water`), Abner's terms for her whole release (`new_terms_sundew`, `new_terms_salt`, `new_terms_nothing`), the colouring (`new_memories`, `new_years`, `new_light`), the patron at the door (`new_door_bryony`, `new_door_wat`, `new_door_lettice`), and the night (`new_night`, or `new_sleep` in the sleep version). "Sent home" drinks the cups at closing the same afternoon: Lettice fills the second of the two cups and sets her own, the first, down empty beside you (`sent_cups`), says what became of her own forgetting (`sent_lettice_forgot` if she forgot her brother, `sent_lettice_remembers` if not), and you drink to Ebba from the second and forget her, every label going blank (`sent_drink`). "Everyone else is all right" brings the village by the same afternoon (`allright_afternoon`), each patron's fate read from the entry on Ebba's list that met it: Bryony told Tom no again and sleeps (`allright_bryony`), Lettice told the bar about the door (`allright_lettice`), Kit has outgrown his coat and was asked what he wants (`allright_kit`), Maud made Abner rehang the gate (`allright_maud`) or, walked to the water, Abner slept till it was light (`allright_maud_water`); then Cobb's count of forty and Agnes growing (`allright_saltcote`), and the chalk moving and Hob's milk turning (`allright_signs`). "Spread thin" opens that morning on Ebba's notes, every page you wrote on stopping partway down (`spread_notes`), the rings still hanging while any keeping stands (`spread_kept`), and, when the mark stuck two weeks running at any point in the year, the same chalk mark for weeks earlier in the year (`spread_stuck`), and plays its last week from Lady Day (below). "The broker" calls Ebba back that dusk too: Wat brings the bottle, she comes to the back step still kept, and Abner offers to hold the lamp while the keeping is let out a little at a time (`broker_calling`); Kit's fate (`broker_kit_grows`, `broker_kit_saltcote`, `broker_kit_easy_end`, `broker_kit_kept`), Maud's fate (`broker_maud_changing`, `broker_maud_grey`, `broker_maud_same`, `broker_maud_water`) and Abner's terms for her whole release (`broker_terms_sundew`, `broker_terms_salt`, `broker_terms_nothing`); she crosses at Candlemas (day 366, below). "Led home" drinks the same cups at closing (`led_cups`, Lettice's clause `led_lettice_forgot` or `led_lettice_remembers`), and you forget Ebba as in Sent home, every label going blank (`led_drink`); Bryony brings her in on the first of the next year's nine nights (day 408, below). "Nine nights" and "Boots that fit" instead play at the next year's nine nights (days 408 and 417, below): once the ending is fixed the ledger and the wall are frozen, so the chapter skip to 16 March shows nothing passing but the dates. Every ending has its scenes, so the plain card for an ending with none never comes | | | day | every ending built |

### A foggy morning at the end of November: day 302

Played only in the "Sent home" ending: every beat here waits on it, so another ending's skip passes it with nothing shown. The calendar
lists fog for it.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 302 | Mon 30 Nov | In the sleep version you are at the counter at four in the morning (`sent_sleep`); a woman who knows every jar comes in out of the fog, calls you by name and asks why the sign is in your handwriting (`sent_stranger`); in the years version your face in the glass is older than hers (`sent_years`); she writes the blank labels back in (`sent_labels`, which clears them from the counter) and you keep one you can't place (`sent_label_kept`), in the light version in your own hand with her name on it (`sent_light`); the kept label stays beside the counter's row of labels; the patron at the door (`sent_door_bryony`, `sent_door_wat`, `sent_door_abner`); last, she has two cups down before the kettle boils (`sent_kettle`) | | | day | built |

### Christmas: day 327

Played only in the "Honest prices" ending: every beat here waits on it. The chapter skip from the ending day's dusk lands
on it, since once the ending is fixed nothing on the ledger or the wall holds a skip back.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 327 | Fri 25 Dec | At dusk, tea over the back step and the jars Ebba says you mislabelled (`honest_dusk`); you and Wat keep for three parishes (`honest_parishes`), priced as you priced Wat's jobs (`honest_terms_chestnuts`, `honest_terms_spirits`, `honest_terms_nothing`); Mr Cobb knocks at the back door himself, since the back room serves three parishes (`cobb_back_door`, keyed on the fiction the ending carries); the colouring (`honest_memories`, `honest_years`, `honest_sleep`, or the light version's news over the step, `honest_light`); Kit's fate in every version: new boots if he was let grow (`honest_kit_grows`), a letter from Saltcote (`honest_kit_saltcote`), Wat alone with a black band after the easy end (`honest_kit_easy_end`), or still nine in boots that fit (`honest_kit_kept`); the patron at the door (`honest_door_bryony`, `honest_door_abner`, `honest_door_lettice`); last, you step out and sit beside her (`honest_step`) | | | day | built |

### Candlemas of the next year: day 366

Played only in "The broker": every beat here waits on it, so another ending passes it with nothing shown.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 366 | Tue 2 Feb, Candlemas | At dusk, after a winter of letting out the calling a little each evening with Abner holding the lamp, Ebba crosses the doorstep (`broker_candlemas`); the queue at the back door, Mr Cobb in it, since you alone in the fen can keep and release both (`broker_queue`); years against sleep decides whether she stays: years heavier, she stays (`broker_stays`); sleep heavier, she goes out free at four in the morning toward the Coldhythe road (`broker_goes`); memories, when heaviest, adds only the blank labels, written back in if she stays (`broker_memories_written`) or left blank if she goes (`broker_memories_blank`); light, she stays and you turn Mr Cobb away (`broker_light`) | | | day | built |

### The empty causeway: days 401 and 404

Played only in the "Everyone else is all right" ending: every beat here waits on it, so another ending passes these days
with nothing shown. Day 401 is the ninth of March, the date Ebba walked out, and the first clear morning after the
ending day.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 401 | Tue 9 Mar | Four in the morning at the counter in the sleep version (`allright_sleep`), or the shop door propped open after a night's sleep in the light one (`allright_light`); the causeway clear and empty to the last post (`allright_causeway`); you write your own name on the last line of Ebba's list (`allright_list`); you can't tell whether it is relief (`allright_sleep_relief`), or you stand in the doorway and then light the stove (`allright_light_door`) | | | day | built |
| 404 | Fri 12 Mar | Josiah passed a woman on the Coldhythe road at first light who wouldn't give her name (`allright_carter`) | | | day | built |

### The next year's nine nights: days 408 to 417

Played only in the "Nine nights", "Led home" and "Boots that fit" endings: every beat here waits on one of them, so
another ending passes these days with nothing shown. The calendar closes the nights from 16 to 24 March in Nine nights;
the wall is frozen at the ending, so no ring gives way in them.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 408 | Tue 16 Mar | At dusk Bryony sets out along Ebba's way to the sundew and the lamp goes in the window (`nine_dusk`). Ebba's line on Bryony's page, that the fen is lowest these nights and a lamp shows far, is written once the Nine nights ending is reached, so on day 284 and no earlier. Nan's finished scarf, when she lives (`nine_scarf`); Bryony's terms for Gran's keeping, a sundew from this route (`nine_sundew_paid`) or nothing (`nine_nothing_paid`). In "Led home" Bryony asks for the lamp and won't say who for (`led_dusk`), wearing Nan's scarf or her shawl (`led_nan_scarf`, `led_nan_shawl`), and is back before it burns down with a woman already let go, who knows the shop (`led_back`); she writes the blank labels back in while Bryony tells you who she is (`led_labels`); you still aren't sure you believe her (`led_doubt`), with the years and sleep signs (`led_years`, `led_sleep`), or in the light version you believe her before Bryony finishes (`led_light`); and she stays to help (`led_stays`). In "Boots that fit" nobody walks the route, Wat's work having filled every night (`boots_dusk`); Kit, still kept as the mix requires, has his ring tied by Bryony, which closes her way (`boots_kit_kept`, or in the light version tied and let go again, `boots_kit_let_go`); Ebba no nearer (`boots_ebba`); the colouring (`boots_memories`, `boots_sleep`, `boots_years`) | | night closed in Nine nights | day | built |
| 417 | Thu 25 Mar, Lady Day | The ninth morning: Bryony's reports (`nine_mornings`), Ebba in (`nine_ebba_in`), the colouring (`nine_memories`, `nine_sleep`, `nine_years`, `nine_light`, with Bryony's answer about Nan, `nine_light_gran_alive` or `nine_light_gran_gone`), then the patron at the door (`nine_door_wat`, `nine_door_abner`, `nine_door_lettice`) | | | day | built |

### Spread thin's last week: days 417 to 429

Played only in the "Spread thin" ending: every beat here waits on it, and each patron's visit also on their way having
been started (a `when` on `way`), so another ending, or a patron whose way was never started, passes it with nothing
shown. Each fate is a clause keyed on its own result, one for every result the visits can leave.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 417 | Thu 25 Mar, Lady Day | Bryony brings the basket on her way to church (`spread_bryony`): marrying Tom after all, in her wedding dress, where the year-one wedding didn't happen: Tom's cough put it off (`spread_bryony_wed`, or `spread_bryony_wed_late` after the second chance's cough draught) or she called it off herself (`spread_bryony_free`, keyed on her fate, so by either visit); a wife since last Lady Day, with the basket one last time (`spread_bryony_married`); she still knows Ebba's route and never saw the lamp in your window in the nine nights (`spread_bryony_route`), or, having asked for a keeping, can't walk it at all (`spread_bryony_tied`). Kept at seventeen, a year older by the parish book with the same face (`spread_bryony_unchanged`) | | | day | built |
| 419 | Sat 27 Mar | Wat (`spread_wat`); Kit grown in new boots (`spread_kit_grows`), at Saltcote (`spread_kit_saltcote`), a black band on Wat's sleeve (`spread_kit_easy`), or still nine (`spread_kit_kept`); Mother Sedge's keepings renewed by someone else once one lapsed, the wrong one included when the almswoman's lapsed (`spread_sedge_wrong`, `spread_sedge_ferry`, `spread_sedge_girl`), or with none lapsed his trade going to a woman in Coldhythe (`spread_sedge_none`); the last of what he owes paid without haggling (`spread_wat_settles`) | | | day | built |
| 421 | Mon 29 Mar | Abner (`spread_abner`) and Maud's fate: one yesterday, the gate (`spread_maud_grey`), changing again (`spread_maud_changing`), still the twelfth of October (`spread_maud_same`), or gone to the water (`spread_maud_water`) | | | day | built |
| 423 | Wed 31 Mar | Lettice (`spread_lettice`): she forgot something and can't think what (`spread_lettice_forgot`) or still sees Jory's face (`spread_lettice_remembers`); her boy still walking (`spread_boy_walks`); and now she walks in her sleep (`spread_lettice_walks`). With her way unstarted and her boy helped, she comes in (`spread_lettice_boy`) to say he sleeps on the tea (`spread_boy_sleeps`) or is home from the reeds (`spread_boy_home`) | | | day | built |
| 429 | Tue 6 Apr | The first clear morning after Lady Day: in the sleep version the shape seen from the counter at four (`spread_sleep`); Ebba at the first post, close enough to see her face (`spread_clear`); the colouring (`spread_memories`, `spread_years`, `spread_light`) | | | day | built |

## Where demand beats the nights

The design doc's "Commissions" wants more work offered than there are nights. The table puts the bible's crunch in March
and a second in autumn, and eases off in April on purpose.

- **Up to Lady Day (days 40 to 51).** Mother Sedge's three rings fall due one on day 42 and two on day 46, each slack for
  one night, and Lettice's forgetting is due on day 51. Day 46 holds two renewals and one night, and each keeping costs
  years, so Wat's diagnosis, which finds the almswoman's ring kept for the wrong reason, is what makes room: letting
  her go frees the night for the miller's girl.
- **Michaelmas to Martinmas (days 240 to 283).** Kit's ring falls due on day 240, Wat's last visit wants an answer by
  day 250, and a player on Abner's way spends autumn nights on Ebba's release.
- **April (days 71 to 89) is the breather.** At most two releases are owed across nine nights. Each sleeps through
  the next morning when it is played, so the nights before days 81 and 89 are the ones to avoid; the nights themselves are not short.

Offers already overlap where the bible dates them, and every one of them can be turned down
(`docs/decisions/counter.md`, "Declining is a verb on every offer"):

- Bryony's first visit (days 1 to 13) is still open when her second (days 4 to 7) and Wat's renewal (days 9 to 13)
  arrive.
- Bryony asking to keep Gran (days 23 to 30) overlaps Lettice's coat (days 26 to 30).
- Lettice's son (days 30 to 37) is open when Abner's first releasing arrives (days 33 to 37).
- In March, Mother Sedge's rings (days 40 to 46, three nights' work on two nights, each a tap from the wall) meet Lettice's forgetting (days 44 to 51), with the
  nine nights between.
- Gran's undoing (days 79 to 89) and Wat's question about Kit (days 81 to 86) are both releases, each paid with a
  morning.

No offer was moved for this: the bible fixes the dates above, and nothing in it or the design doc places another.

## Each decline's echo

Each offer has an echo: a scene that comes only when the offer was turned down, placed on a played day after its due
day (`content/when_checks.py`, `check_echoes`). Echoes ride on days that are already played, never on a day of their own:

| Offer | Echo | Day |
|---|---|---|
| `bryony_tom_cough` | `echo_bryony_tom_cough` | 10 |
| `bryony_tom_again` | `echo_bryony_tom_again` | 54 |
| `lettice_dream` | `echo_lettice_dream`, ahead of her coat | 25 |
| `lettice_coat`, `lettice_coat_held` | `echo_lettice_coat`, `echo_lettice_coat_held` | 31 |
| `bryony_keep_gran` | `echo_bryony_keep_gran`, Nan | 31 |
| `wat_kit_renewal` | `echo_wat_kit_renewal` | 40 |
| `lettice_son_walks` | `echo_lettice_son_walks`, ahead of her forgetting | 41 |
| `lettice_forget` | `echo_lettice_forget` | 54 |
| `bryony_keep_cottage` | `echo_bryony_keep_cottage` | 75 |
| `wat_sedge_rings` | `echo_wat_sedge_rings` | 81 |
| `jory_knocks` | `echo_jory_knocks` | 81 |
| `wat_kit_grow` | `echo_wat_kit_grow` | 89 |
| `wat_kit_again` | `echo_wat_kit_again` | 120 |
| `wilf_forget` | `echo_wilf_forget` | 89 |
| `bryony_asks_seventeen` | `echo_bryony_asks_seventeen` | 120 |
| `abner_maud_sleep` | `echo_abner_maud_sleep` | 125 |
| `nan_undo_gran` | `echo_nan_undo_gran` | 125 |
| `ivy_forget` | `echo_ivy_forget` | 150 |
| `abner_maud_yesterday` | `echo_abner_maud_yesterday` | 176 |
| `hob_moss` | `echo_hob_moss` | 176 |
| `ivy_ring` | `echo_ivy_ring` | 215 |
| `abner_maud_years`, `abner_maud_dropsy` | `echo_abner_maud_years`, `echo_abner_maud_dropsy` | 215 |
| `tom_forget` | `echo_tom_forget` | 215 |
| `wat_teaches_calling` | `echo_wat_teaches_calling`, Josiah | 215 |
| `abner_years_again` | `echo_abner_years_again`, and the answer to what he paid (`abner_again_sundew`, `abner_again_salt`, `abner_again_nothing`) | 246 |
| `amos_bell` | `echo_amos_bell` | 246 |
| `wat_kit_cough` | `echo_wat_kit_cough`, Bryony | 276 |
| `josiah_shawl` | `echo_josiah_shawl` | 276 |
| `hob_forget` | `echo_hob_forget` | 276 |
| `wat_teaches_again` | `echo_wat_teaches_again`, Josiah | 276 |

Abner's last visit (`abner_maud_changing` or `abner_maud_water`, due Martinmas) is echoed on day 284, the ending
morning, before the ending's own scenes (`echo_abner_maud_changing`, `echo_abner_maud_water`). Martinmas stays an
ordinary played day with its night open.
