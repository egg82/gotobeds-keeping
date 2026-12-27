# Village bible: the shopkeeper

Part of the village bible; the index is `docs/story.md`.

## The shopkeeper

The shopkeeper wants to keep the shop as Ebba left it, so that it's ready when she walks back in. She isn't dead: she stands at the far post on clear mornings, so this is grief with no licence to mourn. The trade has to change, so what they freeze is her corner: her shelf, her chair, the blue apron on the hook, her labels as she wrote them. The arc is that corner moving again: your label beside hers, the chair sat in, the apron worn. The player learns early what Ebba did (kept you alive through the marsh fever, paying for it until she walked into the marsh), from clues the game already ships, and watches the shopkeeper copy the evidence down without adding it up. On day 261 Amos says the street knew within the month and agreed never to tell. It lands as humiliation, and the anger shows as an act. Nothing here has a magic effect, and every beat rides an existing channel.

The player names the shopkeeper and picks their gender, and nothing here fixes either. Write "Ebba's one", or the second person as the game does; use "they" in narration only where it can't be avoided.

Marks used below: **shipped** is in content now, unchanged. **new** is proposed content on the channel named.

### The want, and why they stay

**The want:** keep the shop as she left it, so it's ready when she walks back in.

**Why they stay:** she might walk back in, and she shouldn't come back to a shut door or a stranger's shop. And the shop is the one place she still talks to them, a label at a time.

**The frozen corner.** The front of the shop can't be kept: everything in it is boiled, ground and used up, and the street needs its linctus. So the holding goes into a corner. Her shelf stands as she left it that last winter, already out of her order, and is never used. Her chair by the stove, the cushion still dented, is never sat in, until a morning you sleep through and wake in it. Her blue apron stays on the hook behind the door. Her faded labels are copied out fresh beside the old ones and never corrected (shipped `idle_label`). You dust round them. Customers who have stood at this counter for twenty years will stand rather than take the chair, and none of them says why. It is a human mirror of what the marsh does, with no magic effect, ever. [under]

**The chair** is where Ebba sat up every night of the winter she kept you, and you took it for her keeping away from you. Put it on screen plainly and often before day 261, never with a hint. [under]

**The arc** is that corner changing again, which means admitting she may not come back. The labels and the apron carry it into the endings; the chair and the shelf change during the year and colour no ending. Under it sits the old wound, "did she go cold on me?", which the game settles within weeks. What stays closed until autumn is the street's silence. [under]

### The nine years before

What the street knows of the shopkeeper:

- Came down the river from Coldhythe nine summers ago (canon). Proposed: as clerk to the Coldhythe chandler, sent down to settle the shop's account for salt and bottles, which had gone two years unsettled because Ebba's tallies with Josiah were a muddle. They sorted the tallies instead and stayed for the summer, then the winter. The street's joke: "Came to collect a debt and turned into one." [show]
- Lodged their first fortnight in the Bells' back bedroom, before Ebba gave them the room over the shop (`docs/story/village/lettice.md`, "Household and ties"). [show]
- Kept the ledger in a neat hand: the trade-in-kind tallies (butter, eels, eggs, peat) and the Coldhythe orders. Never made a remedy (canon). [show]
- The village called them "Ebba's one" from the first winter (canon). [show]
- Nearly died of the marsh fever three winters ago; the whole street knew. Amos says he had the spade oiled. Write it as a low winter fever, never the every-other-day shakes of the ague. [show]
- After Ebba went, they kept the shop open on her jars, her labels and the herb bed, and people kept coming. [show]
- An incomer of nine years: they know every habit of the street, and nobody has ever told them the reason for one. Ebba kept them out of it too. How the street talks to them, and the stories it teases them with: `docs/story/village/living-with-the-marsh.md`, "How the street treats the shopkeeper". [under]

**The sign** [under, backstory for shipped `sent_stranger_sign`]. A gale brought the board over the door down in the first winter after she went, and most of the paint came away with it. In the spring you painted it again, copying her letters stroke by stroke, and it came out in your own hand anyway. Nobody in the street remarked on it. That is why Ebba, sent home, asks why the sign is in your handwriting. Don't state what the sign says.

### How the player feels it without being told

- **Others notice, in character, and nobody draws the line.** Nan on the honey (shipped `nan_honey_warm`, day 10). Lettice, who gave Ned's things away inside a month, on the apron (new). Bryony asking for Nan's cottage to be left as Nan left it (shipped `bryony_keep_cottage`, day 71). By the street's own custom of wearing a dead person's thing out (`docs/story/village/living-with-the-marsh.md`, "Customs") the corner is the shopkeeper's version of Lettice's coat on its peg, and the regulars see it. At most a regular's eyes go to the apron and away. [under]
- **What Ebba did, shown as avoidance.** The player holds the answer early: the cold hand on day 7 (shipped `walk_hand`), Bryony's gauge (shipped `ebba_gauge`), the column of 58s (shipped `shelf_ebba_clue`, grimoire `ebba_mark_stuck`: the Saturday water mark Ebba wrote on the board behind her jars, stuck at 58 every week of the winter she kept you), Abner's last line, and the first night they sit up themselves. The shopkeeper copies the 58s into the ledger and leaves the foot of the column blank.
- **"Ebba's one".** The engine already swaps a span marked `address` for the player's name once they hand over a remedy of their own (`engine/standing/you.py`), but only `josiah_takes_syrup` uses it, authored "friend". New: a few early regulars' lines get an `address` span authored "Ebba's one", so the name lands as a change.
- **Plain habits stay plain.** Shutters down at first light and up at dusk, the bell over the door Ebba hung, counting, reading the church door from the window every Saturday as Ebba did, the kettle for whoever is in (`docs/story/village/places.md`, "The shop"): none of them measures the arc. The window shows Ebba on clear mornings, as the game already draws her (`engine/marsh/figure.py`), and fog mornings get no grief line.
- **The rhyme with Wat** stays [under]: Wat told Kit he'd misheard, and you misread Ebba's chair.

### Beats, keyed on beat ids

Every beat keys on a beat id with a `riding` entry, never on a date. Each riding scene carries the usual once-only condition on its own id, so it plays on the next played morning that its `when` holds.

| Beat | Rides on | What happens | Status |
| --- | --- | --- | --- |
| `ebba_chair` | riding, no villager | First played morning, after `sleep_tea_label`: you go round her chair to reach the stove. | new scene |
| grimoire `ebba_sat_up` | grimoire, `hand: mine`, about `ebba`, no `learned` | In your notes from the start: she sat up in that chair every night of your fever and never came up to bed. Plants the question for a cold player. | new entry |
| `bryony_says_we`, `bryony_sees_you_home` | the day-7 walk's two endings | One line appended to each: you hang your wet coat on the hook beside her blue apron. She stood at the far post in her jar-filling apron (shipped `walk_ebba`), so the blue one is the one she left, ready for `honest_sealed`. | shipped scenes, new line |
| `lettice_hook` | riding, `villager: lettice`, `{"trust": "lettice", "is": ["even", "close"]}` | Lettice on the apron, and on how easily Ned's things went. | new scene |
| Ebba's shelf clue | the `ebba` shelf's `clue` list, `front/shelves.json` | After `shelf_ebba_clue`, one appended line: the column copied, its foot left blank. Ordering her jars is the shopkeeper's first touch of her shelf. | shipped clue, new line |
| `ebba_chair_slept` | riding, on a played morning that was itself slept through after a stay-up or a releasing | You wake in her chair. A slept-through 9 March is skipped (the day is quiet), and the scene waits for the next played morning that was slept through. A player who stays up and never opens the back room still ends at "The shop" and sees it. | new scene; a scene `when` on `State.slept`, today's morning only |
| grimoire `josiah_label`, `abner_label` | grimoire, `hand: mine`, learned on `{"beat": "josiah_fog_cough", "is": ["josiah_syrup"]}` or `{"beat": "abner_maud_dropsy", "is": ["abner_angelica"]}` | Your first label written for a person, in your counting voice, beside Ebba's label for them (new `hand: ebba` entries copying `book.json`'s Josiah and Abner labels). It keys on the first hand-over of a recipe with `author: "you"`; on the common route that is Josiah, day 30. `idle_label` stays in the pool, so you go on copying hers. | new entries on the existing hand-over |
| `ninth_shutters` | new played day `{"after": {"beat": "walk_to_third_post", "days": 29}}`: day 36, 9 March, with two ordinary customers | The one clear March morning, the anniversary of the morning she walked out. You stand holding the last shutter. Ebba is in the window. People in the street keep their eyes on the street. Amos's handbell sounds at the church door (shipped `idle_bell`), and nobody comes out to see why. | new day and scene; the day is `quiet` (`docs/decisions/days.md`, "A quiet day is one whose own scene wants the morning to itself"), so nothing rides on it |
| `abner_offer` | day 215, Abner close | "She kept you through that fever, so the last line on her list is yours." | shipped |
| `amos_pear` | day 215 | Unchanged. "Never could work out who she meant" is the silence holding. | shipped |
| `amos_street_knew` | new played entry `{"after": {"beat": "amos_pear", "days": 46}}`: day 261 | The street's silence broken (next section). When Amos has gone, you turn her chair to face the wall. | new scene; the 58s variant needs a scene `when` on `State.clues`, which the engine already records (approved) |

The turned chair aims the anger at Ebba and the street at once, and nothing resolves it on screen.

### Day 261: the street knew

At the Michaelmas vestry (day 240) Amos read Hob's name off the drainage commissioners' list, the first village silence he has broken in public (`docs/story/village/hob.md`, "Want and secret"). Three weeks later he comes across in the morning, holding his hat. He doesn't say why now; the vestry is the reason, and the player can put it together. It plays on every route still running on day 261, "The shop" included; "Into the marsh" is fixed before it on most runs and never sees it. Three variants, keyed on beats: [show]

- **`abner_offer` was seen** (Abner told you on day 215 that she kept you): Amos confirms only that the street knew.
  - "Abner told you, I gather. About the fever, and her."
  - "The rest of it is that we knew. The whole street, within the month. The chalk sat where it sat, Ebba sat up in that chair, and any of us could put the two together."
  - "We agreed you weren't to be told. I agreed with them."
- **`abner_offer` was not seen:** Amos carries both halves.
  - "That winter you had the fever. She kept you. That's why the chalk sat where it sat."
  - Then the same two lines about the street.
- **The player found the 58s** (`ebba_mark_stuck` learned), added to either: narration opens on the column in the back of the ledger, Ebba's 58s copied out one Saturday to a line. Then he takes the loose leaf from his coat and puts it by the scales.
  - "That leaf is mine. A pencil mark for every Saturday the number stuck. That winter it stuck 17 Saturdays running. I've not had a run like it since the Saltcote winter."
  - 17 is also the length of Ebba's column behind the jars. He says nothing about her column; the player lines the two up.
- He leaves without being answered, and the shopkeeper says nothing. Narration: "When he has gone across to the church, you turn Ebba's chair to face the wall." "We agreed you weren't to be told" belongs here, never in the pear scene, and no line before day 261 gives the agreement away.

### How each ending is coloured

Only the labels and the apron carry the arc.

- **Nine nights.** The lamp Bryony walks toward is in your window. New line on shipped `nine_ebba_in`: Ebba hangs her wet apron on the hook beside the blue one.
- **Honest prices.** The blue apron goes into the bottle (shipped `honest_sealed`). She never comes in, so the corner stays empty and you go out to her (shipped `honest_step_out`).
- **Something new.** She sleeps upstairs on the sleep you gave up (shipped `new_night_sleeps`), cross about the back room: each made the same choice for the other without asking. Sleep version only, she sits up with you (shipped `new_sleep_counter`).
- **Sent home.** The sign in your hand (shipped `sent_stranger_sign`), and the label you can't place (shipped `sent_label_kept`), which in the light version says Ebba (shipped `sent_light_label`).
- **The shop.** Your label beside hers, and you still look for her before you light the stove (shipped `shop_new_label`). The corner is untouched, and the unanswered silence is this ending's dark.
- **The broker.** Years version only: she sees your grey face in the glass and stays (shipped `broker_stays`). Sleep version: she goes (shipped `broker_goes`).
- **Led home.** Every label blank, and she writes them back in (shipped `led_labels`), then moves two of your jars (shipped `led_stays`). Nothing of yours survives; the stranger is the point.
- **Boots that fit.** She stands no nearer (shipped `boots_ebba`); years version only, Bryony buys your tonic (shipped `boots_years`). The apron stays on its hook.
- **Spread thin.** She stands at the first post (shipped `spread_clear_post`). The apron stays on its hook.
- **Everyone else is all right.** Your name on the last line (shipped `allright_list_yours`). New line, both versions: you fill the jars in her blue apron, and before the day is out it has linctus down the front. The ending never says what you feel (shipped `allright_sleep_relief`).

### Sample lines

Narration (speaker `shop`). No named feeling, no maxim, and each ends on an act or an object. Amos's day-261 lines are in the section above.

1. *(`ebba_chair`, day 1)* "You go round Ebba's chair to reach the stove. On winter evenings the two of you used to squeeze into it together." (The opening says you stayed because of her; this shows how close you were and leaves the word for it to the player. That she mattered to you is never left open: a player who read the opening took her for the shop's last owner.)
2. *(shelf clue, appended)* "You copy her column into the back of the ledger, one Saturday to a line, and leave the foot of it blank."
3. *(`ebba_chair_slept`)* "You wake in Ebba's chair with the stove gone out. You don't remember sitting down."
4. *(grimoire `josiah_label`)* "Josiah, fog syrup. One spoon at night. Two on Tuesdays and Fridays, for the cart."
