# Decisions: art, sound and text

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## Real art only

Every sprite, prop and portrait comes from the owned packs (Time Fantasy first); no agent draws or redraws a figure.
In-game text uses the pixel font Pixelify Keeping (on a phone the Plain font until the player picks one: a new player there could not read the pixel one, and the opening has no way to Settings; owner, 2026-12-26), frames are pixel-square, and keepings are drawn as charm rings on pegs.
Pixelify Keeping is Pixelify Sans 1.000 with three glyphs redrawn: upstream's B has one counter and reads as G, its 5 has a rounded top and reads as S, and
its C has a one-row opening and reads as O, and no upstream release fixes any, so the bundled derivative draws B with
two counters (#220), 5 with a flat, square-cornered top bar (#897) and C with a three-row opening (#903; the changes are
noted at the top of its OFL text, and `app/tests/web/test_font.py` rasterises "Bryony BG", "5S" and "CO" to keep them). Ebba's hand is the same face slanted, except in the grimoire, where it is set in Atkinson Hyperlegible (already bundled for the Plain font) so her lines and the player's read as two hands at a glance, checked in a browser by `app/client/render/fit/hands.mjs`; under the Plain font the slant and the violet carry it. Neither font ships an italic, and a slant is synthesized only where it
means something: Ebba's hand, and the calendar's rumours. Narration (the shop's own lines, which carry no name) reads apart from speech by its dim ink and a thin rule
in that ink at its left with the text indented off it, in both fonts, in the talk slip and the diagnosis request alike
(design session, on #548); the opening's page is all narration, with no speech to set it apart from, and keeps its own
inks. A glyph that reads as another letter is a defect (design ruling on #103),
and `app/tests/web/test_font.py` renders "Bryony BG" in the page's face from 11px to 40px to keep B from reading as G.
Label text is set no smaller than 11px, the smallest size at which every letter of hers stays distinct, checked by a
render at phone width.
Every villager who speaks a line or visits has a face in the faces spec, the same pack and style as the rest and
distinct from every other: Wat from the military sheet (a worn, grey-streaked face for a man of thirty-four who looks
fifty), Tom from the first character sheet (young, as Bryony's own age). Ebba, who speaks no line, has none.
A portrait always shows the whole face, scaled to its frame and never cut off, at any width. On a phone the window takes about
a third of the width so a causeway post and Ebba's figure read; `app/client/render/phone-counter.mjs` measures both in a
real browser at 360 and 390 wide.
The counter and the back room are the room and the ledger (the owner's layout B, #771). On a desk screen the room takes
the left column, the wall over the counter top, with nothing laid over the wall; one ledger column at the right, 28em
wide, holds the words: the day's label, the customer's face in a hatch beside it, the talk and its choices, the owed
notes, and in the back room the years spent, the night's slips and the Stay up card. With no customer the face's hatch is
not drawn and the day's label takes the column's full width (the portrait's `empty` state, never a line's text, #1007).
Text grows down the ledger, and when it outgrows a short screen the column scrolls, never clipping a note (#1011,
`app/client/render/fit/ledger-col.mjs`). The bottom bar runs under both. A price or trade card is an object the player picks from, not talk, so on a desk it sits on
the counter top at its right, by the ledger's edge, while it is asked; its rows follow the choices' order and open with
their words, and it covers no stock, tool or candle (design session, #771). The back room's rings hang from iron hooks
on the beam beside the window, each further row under its own length of beam, never hidden: as many to a beam and as
large as let every ring show without the wall scrolling (`app/client/src/backroom/pegs.ts`), so six slack rings fit a
1080p laptop at normal text and a 4K screen at every text size (#790). The wall has one Renew, under the beam, for the
slack ring last tapped (the first until another is), so its cost is said once however many rings are slack. On a phone the two stack: a strip of the room
with the window at a third of the width, then the ledger, with a price card straight under its choices, then the
counter top. Nothing is squeezed to the viewport, so a note never sits under a choice
(`app/client/render/fit/wall-note.mjs` checks it from 390 to 768 wide). Superseded (2026-12-07, #771): the three bands, with the window,
the day's label, the face and the talk all on the wall over the counter top.
The room's own art (the wall, its furniture and dressing, the counter top's things, the back room's floor and work
table) is cut whole from the packs and drawn at one whole-number scale per view, set so the door is about half the
wall (`app/client/src/counter/scale.ts`). On a desk the wall takes 40%
of the room's height (design session, on #772): 50% at scale 5 was ruled first with 40% as the fallback, and at 50% day
150's fullest stock spills the counter top at the large text sizes on a 1080p laptop at 150% zoom. The counter top
there has two rows: the stock right under the wall line, each tile its icon beside its name and count, and the front
edge under it, with the tools and then the books, bottles and candle at the right. The front edge never moves, whatever
the stock or the card beside it: the stock takes the space left over it, in as many columns as fit (a thing with a note
takes a full row), and when it still doesn't fit it scrolls in its own box, its scrollbar shown and its foot fading while
there is more below (design ruling, #1224). The fit check's fullest stock shows whole without scrolling; every ingredient
and remedy at once scrolls, on a 4K screen too. `app/client/render/jars/desk-stock.mjs` checks that stock from 1280 by
720 to 1920 by 1080, at the normal and the largest text. A phone's strip is the corner only
(the chair, the stove and the door beside the window), its wall 38 of the room's art pixels tall; its candle keeps a
smaller scale, so the counter top's one row still holds the jars, the tools and the candle. Superseded (2026-12-07,
#772): the wall at 34%, its stove and candle at a scale of their own.
On a phone the counter top is as tall as its stock and the page scrolls; the stock never rides above the room line, and the
bottom bar stays pinned inside the screen at every scroll position (design session, on #693). At 300 wide and under the bar is taller and
its labels smaller, so no two labels touch, the night's long End label included (#1012, `app/client/render/fit/bar-labels.mjs`). With little stock the counter
top fills the rest of the screen. `app/client/render/jars/tall-stock.mjs` measures the fullest stock at 390 by 667.
Every screen fits a desk screen at every text size, in both fonts (owner, on #548): from a 1080p laptop to 4K at 100,
150 or 200% scaling, at browser zoom up to 150%, every line and control shows whole, nothing spills out of its part of the
screen over another, and the page never scrolls. Text wraps or its box grows. On a 4K screen at 100 or 150% scaling nothing scrolls, even inside its own box. Only on a smaller
screen at a large text size may a box scroll, and only when it holds a long run (the calendar's week), with its
scrollbar shown and the rest of the screen still in view. `app/client/render/fit/fit.mjs` checks it in a real browser. It
also walks the counter, a cart afternoon's supplies sheet with its payment prompt, the End sheet, the mortar, the back
room, the window and the diagnosis table at 260 by 563 (a 390-wide phone at 150% browser zoom): there the column scrolls
down, as on any phone (the counter's, the back room's, whose rings wrap onto rows under the beam rather than scroll
sideways, and the diagnosis screen's), and the mortar's recipes scroll in their own box under its head; the window sheet
fits the screen without scrolling. Every line and control still shows whole inside the screen's width. Clips
that size found are held by name in `app/client/render/fit/held.mjs`, a list that only shrinks (empty now).
A ring's own screen (renewing, or a one-tap releasing) holds its ring, price and buttons at every width: the ring is drawn in pixels at the art scale, so the sheet
is as wide as its ring where the ring is wider than the sheet's 30 em (a desktop screen tall enough for the crowded ring, at the smaller text sizes), never past the screen.
The fit check also asks that no word or control of that sheet sits past its edge, at the smallest text size on a 1280 by 800 screen (#1169).
The diagnosis table's words read whole inside their own box: the fit check walks the three-ring case (Wat's) with the ordinary one at 260 by 563 and the largest text, and the three-ring case at 260 at the normal size and at 390 at the largest, and asks that no header or row label runs out of its own button or breaks inside a word with no hyphen shown (#1195). On a phone at the larger sizes the table's corner gives up part of its share, and on a phone under 380 wide, where hyphens alone are not enough, the table's words grow by only a fifth of what the rest grow. A long word breaks only at a hyphen: the browser's dictionary, or a soft hyphen the content puts in a name it cannot break (the ferryman's and the almswoman's). At the normal size on an ordinary phone, and on a desk, no word is broken.
On a phone at the large and larger sizes the table gives up its corner (#1238): a row's name takes the row's whole width with its answers
under it, the headings wrap across as many lines as they need, and each cell carries its condition's name above its answer. At the normal
size every table keeps its columns, since a player reads an answer by the heading over it; a table of four headings on a phone gives them some of its
corner's share, so the widest ("Rheumatism") stays inside its button's frame, though its end letters touch the dotted line. A table on a desk is as it was. Every part of the table says its role, so a
screen reader still reads it as a table in either layout. The grid-words check
(`app/client/render/fit/grid-words.mjs`) walks Tom's green ache and the cases with the widest and longest condition word and the widest row
word at 390 wide, at every size in both fonts, and asks that no word of a row name, heading, answer or cell breaks inside itself, runs out of
its box or comes within 2 px of its edge. That edge is the button's outer one, frame included, not the dotted line drawn inside it. The two-ring-wide case at 260 keeps its soft hyphens; the browser's own hyphenation is off in the stacked layout.
The threading, unthreading and bottle screens are walked there too. Their layer is the phone's column in the same sense (it
scrolls down on a phone, as the counter does, so a player with a long reading can reach the foot), and what it must not do
is run wider than the screen: on a phone the ring takes the screen's width, shrinking from its whole-scale size, and a
crowded ring's captions wrap at a share of the screen's width.
The bought art never enters git or a public image (`docs/engineering/shipping.md`, "Assets"); screenshots of the game in the
README may show it (owner, 2026-11-30).

- **Rejected:** Mana Seed. Its licence bans use alongside AI-written code.

## One start press, and motion that comes to rest

A new game has one start press: "Open the shop" on the front page (the owner's direction, 2026-12-01, via the design
session, #333). The shop's name, "Gotobed's Keeping", starts behind the fog and comes clear once per page load, then
rests; the button is clear and can be pressed from the first frame. The opening begins at the account book, where the
player signs.
The fog covers the title moment on the front page only. The opening's counter pictures stand still.
The window's fog holds still everywhere: the rows of it the window shows are one flat colour, so its drift was never seen.
Screen motion plays once and comes to rest, so a settled screen redraws nothing: the front page's fog drift, chimney smoke
and lantern glow end with the name's fade, carried on through a redraw rather than restarted (`--since`, set by
`app/client/src/front/lane.ts`). Moving art moves by `transform` or `opacity` only, never by repainting a filtered
layer. The motion setting, which follows the device's reduced-motion setting until the player picks one, stops all of it,
and the name then shows clear at once.

The shop keeps a few small things moving: the candle, its glow, the stove, a lit control's outline, a working's fire and
the window's rain or snow. Each is an endless animation the stylesheet pauses, and one clock (`app/client/src/shell/idle.ts`)
moves them only when a picture changes: the rain, the snow and the fades 15 times a second, and a sprite strip on
whichever of those beats is nearest its next frame, so all of them share one drawing. A running endless
animation draws at every refresh, 120 times a second on a fast screen; no screen may run one (`app/client/render/actions.mjs`),
and the counter's frames are counted (`app/client/render/room/idle.mjs`).
What falls outside the window is drawn between the still layers of the view, never inside a filter: a filter is worked out
again for each picture beneath it. At night the snow and the rain are drawn in the colours the night's grade gives them
(`app/client/src/counter/room/night.css`, held by `app/client/render/night-room.mjs`).

- **Rejected:** a sign step after the front page with its own "Go in". It was a second start press, and the owner read
  its drop shadow as a second button.
- **Rejected:** fog that drifts forever. Even moved by `transform` alone, a full-width layer is composited every frame.

## Sound is presentation

The door is a threshold you feel (design doc, "Pillars"), so sound follows where the player stands and nothing else.
The page plays music by place: a quiet, sparse loop outside the door on the title, an adaptive folk track in the shop
with every layer, and the same track thinned to its slowest layer in the back room. Outside the window it plays rain
only on a day the calendar says rains, and wind on any other (design ruling on #113). Stepping from the shop into the
back room fades the full mix to the thinned one in step, quiets the weather, brings a clock up and lets in one gust at
the back room's door; coming back out is quiet. Opening the counter from the title ends the causeway's tune within 0.4 s, so none
of it plays under the shop's own music. The place is a field each page state gives (`hearing()`), and the weather is
the calendar's id on the day, never a roll or the wall clock. Nothing is timed and no server state changes: the fades
are presentation, and the only thing kept is the player's Sound choice and volume sliders, per browser with the other prefs.
Volume is four sliders: music, the room (rain, wind, the clock) and effects (the door bell, the gust), each under an
overall one that scales all three, so a sound plays at its level times its kind times the overall and an effect is never
louder than the overall allows. Each sound's kind is a field in `mix.ts`, never its file name. A slider's 0 is gain 0,
silence, never a quietest step, and the overall at 0 rests the audio as sound off does. The old quiet, medium
and loud read as overall positions 60, 80 and 100, which are the -14, -7 and 0 dB they were, so nobody's sound moves;
the three kinds start at full (design ruling on #549).
Sound is on by default and begins with the player's first tap or key, since browsers hold audio until then; there is
no autoplay and no prompt to enable it (design ruling on #113).

A phone holds no more than 48 MB of decoded sound at once (a decoded second is 4 bytes a channel at 48 kHz), in any
place and while crossing between two: the page decodes only the current place's sounds and drops the rest once they
have faded out, the shop's music is one whole phrase of 60 s or less, chosen where the bars after it sound most like
its first bars, and every bed, the gust and the bell are mono. The causeway's loop stays whole, in mono, because its bars do not
fall on an even grid to cut on. `app/client/test/sound/budget.test.ts` sums it from sizes captured from the real cut
set.

What plays where, and how loud, is data in `app/client/src/sound/mix.ts`; which file each role is, its window and the
loudness it is levelled to are data in `tools/assets/specs/sound.py`, so a re-pick is a data change. Every pick was
made by measurement and description and waits on the owner's ears: the listening room (the `audio-curation` skill)
puts three levelled candidates per job beside the shipped one. Audio is cut set content like the art, served from the
assets volume and never in git or the image.

- **Rejected:** fading stems at runtime. Each track's stems are mixed by the cutter into two loops of one length (full
  and thinned), so the page decodes two buffers per track, not four, and they stay sample-locked to fade across.
- **Rejected:** `<audio>` elements. Two of them drift apart and loop with a gap; Web Audio buffers do neither.

## Lines are written before they ship, never at runtime

Every line in the game is written at authoring time, by an LLM with the `writing-craft` pass, and lands in content
data; that pass is the review. Nothing generates text while the game runs (owner, 2026-11-30). A line ships only if
it is true in every state it can fire in.

- **Rejected:** runtime generation. It would bring prompts, rates, fallbacks and a cost budget into a game whose
  lines can all be known in advance.

A line never states an hour, a day or a count that a data field owns (owner, on #343): the recipe label said "steeped
for an hour" while the card said two, because a recipe's hours fall with each making. Where a line truly needs such a
figure, its data carries a placeholder field filled from the same function the card uses (no line needs one yet). Lines are
read for this by a writer, never checked by a pattern over words ("two pats of butter" is not a number to fill).

## The story shows before it tells

Show, don't tell, wherever a picture can (owner, 2026-12-01, on #334). A line never narrates what the screen already
shows, and carries what a picture can't: who the player is, the ague, that they have never made a remedy. Clue lines a
decision depends on are still said outright (the three-clue rule); showing comes first, but is never a reason to drop a
line the player needs.

- **Each line names its picture.** Any scene's line may carry its picture as explicit fields, never keyed on its words
  (#336): a `backdrop` (the counter; the causeway through the window; the shop's front, as the front page draws it,
  with its door open; or the causeway from the back door, with the step across the foreground), the posts its still
  `figures` stand at (0 is the back step, which only the step's picture shows), and a `light` (dawn, four in the
  morning, dusk, or a lamp-lit night, which also stands a lamp on the window's sill). The parser refuses a figure or
  light without a backdrop, an unknown value, and a figure at a post its backdrop can't show. Every line of the opening
  has one: the counter, empty and dimmed, for the room the player is about to work in; the window's causeway in fog
  with nobody on it for the line where Ebba walks out past the third post. At the counter the picture covers the room
  (the wall and the counter top, beside the ledger, and behind it on a phone) while its line is read, fading in once over the room and then holding still, and a line with none shows the room; a picture that takes over from one outside the room (the window, the step, the front) shows at once, without the fade, so between two pictures outside not one frame shows the room (#455; `app/client/render/scene-moves.mjs` walks every such scene); on a narrow screen its view covers the width rather than the height, so a figure at the nearest post stays whole. On a phone the causeway and the step take the wall's place above the strip (300 CSS px tall), leaving the counter top as the room, rather than lying behind the ledger under an empty band (#1016; `app/client/render/fit/scene-band.mjs`). The page never draws
  what didn't happen, so a figure stands only where the line's scene puts someone, and a line whose figures can't match
  its words carries no picture (design ruling on #336): the shopkeeper sitting beside Ebba on the step, and standing
  in the open doorway, which the kit's standing figure and the front's empty door can't show. A beat whose picture
  needs art the kit lacks has none until that art is picked from the packs. No owned pack has a child that reads as one
  as a silhouette (the Elements core pack's children all have ribbon or pigtail tufts that read as ears), so Agnes
  walking up the causeway has no picture, and an adult never stands in for her.
- **The room has its stove.** The shop's lines light it, open it and burn things in it, so the counter draws it: the
  Hometown pack's iron stove, picked and never drawn, standing on the wall's foot at the right, a stove's width in
  from the wall's edge, and clear of every control, the window and the portrait at phone and desktop widths
  (`app/client/render/phone-counter.mjs` measures both). Its four coal frames loop by background position like the candle and stop
  under the motion setting. A line about the stove names the counter as its backdrop, which draws no pane of its own:
  Jory's coat on the coals (`coat_burns`, `coat_dried_burns`, `coat_burns_late`).
- **The endings' closing images and a few story beats have pictures**, each from its line's fields: the walk to the
  third post on day 7, Ebba first at the back step, the empty causeway (Everyone else is all right), Ebba at the step
  at dusk with tea over the sill (Honest prices), the lamp in the window and the two on the step on the ninth morning
  (Nine nights), Ebba walking in at the back door (Something new), the shop's front in fog with its door open (Sent
  home), Ebba at the far post (The shop), at the first post (Spread thin), the figure at the third post (the marsh
  walk), and the mixes at the back step and the front door. A line that only described what its picture now shows was
  cut (the clear causeway, before "Nobody is standing at any of the posts").
- **The ledger shows the news.** Ebba's last entries are written in her hand, each with its date; then the dates carry on
  from the day she went, with nothing written beside them, and her jar label. The empty lines are the news, and the
  `news` field names the line they appear with.
- **Readable a step at a time.** The lines read so far stay above the one being read, so the player sees where they are.
- **The opening ends by easing into the counter.** The last line is the first morning, with the bell ringing; its button
  hands the named save to the counter beneath and the layer fades away once, as the first visitor is there. No
  other picture moves.

## A diagnosis clue shows its fact, and one per case names it

Reading a case's clues should take a moment's thought, and get harder as the cases grow (owner, 2026-12-04, #558): when
most clues repeated their feature's own words, reading the boxes cost nothing. Difficulty still comes from the size of
the problem, never from hidden information: a shown clue is said outright, as evidence one step from its fact ("His
boots still fit him" for not grown), so every careful reader reaches the same yes or no.

- **One named, the rest shown.** Outside the plain start, every case names exactly one of its feature clues plainly and
  shows the rest: two features, one shown; three, two; four, three; five, four. Each step of the season ramp
  (`docs/decisions/counter.md, "The front room's ordinary customers"`) adds one box, and that box is shown. The plain
  start, the guided First and the story visits of days 1-2, names every clue.
- **The crux is always shown.** The named clue is a supporting fact, never the one the case turns on: naming the crux
  turns subtext into text ("Plainly, she doesn't want this wedding herself"). The crux is the feature that rules out the
  condition the villager's own guess names, or, when the guess is right, the feature only that condition has. One
  exception: on day 10 Wat says Kit's wish outright and waves it away in the same breath ("I tell him he's dreaming"),
  so the subtext survives (#557).
- **A no is evidence too.** A denial is shown as something seen that rules the feature out ("I've slept cool and dry
  every night"), not as a bare "isn't".
- **The whole visit counts.** No line a visit speaks before the serve may state a shown feature outright. Lines after the
  serve, which tell the player why the remedy was right or wrong, may, since the diagnosis is already committed.
- **True in every state it fires in.** A line shared by a case's seasonal readings makes no claim one of them breaks.
- **Kept by review, never by a check.** Whether a span names or shows is prose, so it is read, not gated
  (`docs/decisions/principles.md, "Behaviour keys on fields, never on words"`).

## Lines carry the scene in full sentences, and every name is introduced

The story is largely text, so its lines have to carry the scene and give the reader something to picture (owner,
2026-11-30, carried over from Ostmere). A line is made of full sentences that read in one pass, and it says each thing
once. Voice comes from word choice and rhythm, never from dropping words: a fragment that has to be decoded on a second
read is a defect, however much character it has.

No person or place the player hasn't met goes in a line without a phrase saying who or what it is. The shopkeeper has
kept the shop's books for nine years and knows everyone; only the player is new. So the phrase comes through what the
shopkeeper knows: the opening, or the shopkeeper's own recall, at most one line of it in narration where a line would
otherwise name someone unexplained. A villager never explains themselves, and no line tells the shopkeeper what they
would already know.

**A first meeting is an arrival** (design ruling on #336: the page shown at first sight "feels like homework rather than
storytelling"). Before the first beat that brings a villager to the counter, whichever beat it is, their `arrival` lines
are read like any talk line, with their portrait and no picture: one line of narration, then their greeting in their own
voice, before they ask for anything. The narration says only what the shopkeeper's eye sees then (straw on a coat,
widow's black, Mr Cobb stopping to read the church door); ages, trades and routines come out in their own greeting or a
later visit, never as a stated fact. An arrival reads right before any beat that can follow it, the back step
included. A villager is met once a beat of theirs has been at the counter (`State.met`), so letting the slot or the day end over a
visit that never reached it leaves them unmet, and they arrive when they do come, once: a beat let go unreached that later reaches the counter meets them then, so a second scene of theirs the same day opens with no second arrival. A first meeting plays one entrance (#956). A line that brings someone in is marked `enters`: the narration line of every arrival, and the first line of a beat that opens with them coming in (Nan sitting down or knocking at the back door, Abner with his hat in his hands, Hob in from the milking, Wilf on the step with the bottle, Wat in before the shutters are down). When a villager's first meeting is a beat that opens on such a line, that line is their entrance: their arrival is skipped, and the beat going meets them, so the arrival never comes later. Those beats keep the line at later meetings, where it is needed. Mr Cobb's arrival is the pony and trap pulling up and his first words, and `cobb_introduced` goes on with the church door. The simulator fails a first meeting that plays more than one `enters` line (`sim/showings.py`). Every arrival has exactly one `enters` line, a content check (`arrival_entrances`, `content/arrivals/checks.py`). Nothing opens beside them. What the
shopkeeper knows of them is on their page in the grimoire, which the counter already opens, and their account-book page
there keeps what they trade and Ebba's labels. Each fact about them is an entry written where the player sees or hears
it (`learned` by `met` for what the arrival showed, or by `shown` for a beat's lines), so the page fills in over their
visits, never all at once; a fact no visit shows is cut. The simulator fails a first meeting that does not open on the
arrival or on the beat's own entrance (`app/gotobeds_app/sim/showings.py`) and an entry no policy's run writes (`app/gotobeds_app/sim/story/history.py`).

- **Rejected:** clipped lines for voice ("Two sacks, dry, which is more than I am"). The owner had to read them twice.
- **Rejected:** villagers introducing themselves or each other. It reads as contrived to a shopkeeper who has known
  them for years.
- **Rejected:** the villager's account-book page opened beside them before their first visit. It read as a profile
  handed over before anyone had said hello.
- **Rejected:** a counter control for the account book. The grimoire's villager page already holds it.
- **Rejected:** a picture behind the arrival (the shop's front with its door open). It showed an empty doorway, needed
  an exception for an arrival at the back step, and covered the room's controls while it was read.

Ebba has no face, so her few spoken lines, one at the close of each ending she is present in, are drawn in her hand:
the slanted violet face of her notes, with no portrait (owner, #758). It is the line's `hand` field (`"ebba"`), never a
reading of who speaks.

## A regional turn of phrase belongs to one speaker

A regional or folksy marker ("I'll not", "I'd sooner", "folk", "I've a", a tag question) is kept only where it is one
speaker's own and fits their bible entry. Used by two or more speakers it is the writer's habit, not a voice: the
speaker it suits best keeps it and the rest say the same thing plainly (design ruling on #586). A voice comes from what
a person talks about and how their sentences run. A new marker is counted across the whole cast, with the lines
rendered, before it ships.

- **Rejected:** a shared stock of rural phrases across the cast. Readers took it for one writer's tic.

## A quantity, or a change in one, is a figure, never a sentence

The full-sentence rule above is for story lines and narration. A quantity (stock, hours, years, memories) or a change in
one is a figure: a number, an arrow ("0 → 1") or a unit ("2 h", "−3 years"), with at most one short label ("Stock",
"Owed", "Takes") and never a sentence. It is drawn from the same view field the sentence used (`figure.ts`).

- **Named states stay names.** Trust bands, seasons and moon phases are not numbers, and showing a band as one would
  expose a hidden stat. A warning about an ending, a consequence ("You'll sleep through tomorrow morning") and a date stay
  words.
- **Every figure is said in words too.** `figureEl` gives each a role and an `aria-label` ("Stock: 0, then 1"), so a
  screen reader still hears a sentence; a test fails a figure drawn without one.

## Paper has one elevation

Every raised paper surface (the slip, notes, the case slot, sheets, leaves, recipes, pins, the front page's notes, tags and
sheets) casts the same shadow, `--lift`: two art pixels down, 30% black. Nothing that isn't paper above the room casts
one: dark frames, plates and boards sit flat, and an inset line or a halo stays a highlight, never a shadow.

- **Rejected:** a heavier shadow for sheets. A sheet is the same paper, laid over the room; its size already says it is on top.

## The room is darker at night

During the night slot the counter and the back room get a night grade, keyed on the slot id the server sends: the wall,
planks and counter edge drop a step below the day's grade, and the candle's lamp lights the planks in the palette's amber.
The room's own art drops the same step, and only the stove, the hearth and the candle light it; by day the window and
the stove do. Text, controls, faces and icons keep their day look, so nothing gets harder to read, and no sprite is drawn
or redrawn.
Day 1's first night gets it like any other. It is checked in a browser by `app/client/render/night-room.mjs`.

## The screens opened from the room sit on the room's art

A screen or sheet opened from the room is drawn on that room's art with that room's grades, from one set of tokens
(`app/client/src/counter/room/grades.css`): a ring under the back room's table at night, a daylight form and the
diagnosis under the counter's top (with its night step), the shelf boards on the same top, a phone's ledger band on the
room's wall, and the window's frame in wood. Each surface takes the grade its material has, with no hue shift. Only what
is outdoors stays in the fog's green grade: the causeway, the lane's sheets and the view through the window.
The interface (slips, cards, buttons, text colours) keeps its own palette.

## The room changes with the story

The room's pieces follow the save's story (#773): your coat on the peg after day 7, Lettice's cups on the shelf once kept,
Wat's jug on the counter while his bottle is owed, Cobb's notice on the door. Each of the room's places (the chair, the
peg, the door's hook and notice, the window's sill, the wall shelves, the counter's front edge, the back room's crates and
table) has a list of options in `app/gotobeds_app/content/data/room/dressing.json`, each a piece or nothing and a `when` in the grammar visits and
scenes use; the first option whose `when` holds is the one shown, and the last, with no `when`, is the place's default.
The server works out each place's piece from the state the view is read at (`dressing` on the state view), so two
scenes on one night show what the slot holds; the page draws the piece and derives nothing.

- **Every ending changes the room** at least once, a silhouette or a value (a test keys each ending to an option, and
  the sim shows it in the runs that reach it). Boots that fit does so through the second level of crates.
- **A piece the text moves leaves its place when its scene is seen.** The blue apron's hook is empty once Nine nights' close (Ebba ties it on),
  Honest prices' calling (you push a strip of it into the bottle), Everyone else's apron and Led home's morning have been seen (#1186).
- **The counter's open wood is the stock's.** Dressing stands only on the wall and the counter's front edge, beside the
  books, the bottles and the candle; on a phone that edge is hidden, so the gap between the turn-down card and the
  buttons stays empty.
- **One piece per place, no OR, no window after a beat.** Alternatives repeat as options, a piece is taken away by a later
  beat, and a place that needs two things becomes two places. A season is a `when` too: the sill's season piece is data,
  and winter sets none.
- **Real art only:** every piece is a cut from the packs, and a pair (the two cups) is one cut the page sets down twice.
- **Rejected:** the hearth going out (Nine nights, Into the marsh). Both of its scenes fall in a day slot, and the back room
  is only seen at night. Your coat as the hooded cloak icon: at 6x it read as a helmet.

## Captions draw above the cord

On a renewal's ring screen (a one-way releasing's has no captions) each caption plate is opaque and draws above the cord and its
stretches; the cord stays where it is (design session, #722). The counter's translucent plate lets the cord show through
on the sheet's light ground, so the sheet's plates are solid and keep the counter's light text. It is checked in a browser
by `app/client/render/ring/captions.mjs`.

## A greyed Settle on it says what is missing

Settling a diagnosis takes two picks, the condition (on its column head) and the remedy (owner, 2026-12-06, #625). While
"Settle on it" is greyed on an unguided case, a line under the foot names the pick that is absent, keyed on the plan:
neither, the condition only, the remedy only. It is the counter's shop line, and is gone once both are picked. The
guided First has its guide's own words instead.

## A fizzled Settle on it says why

Design session, #1100. A commit the grimoire refuses (`fizzled`: it does not list that remedy for that condition) shakes
"Settle on it" and puts a line under the foot: "{remedy} won't help with that.", the name that of the picked remedy. It
names no condition and gives no answer. The control stays live, and the line goes when the plan changes.
The remedy stays tied to the condition picked: one the grimoire does not list for that condition fizzles, and settling stays two
picks (the owner, 2026-12-13).

## Every note on the wall has a title

Design session, #1100. A ledger note's title says what the shop owes: "{remedy} owed" (or whom one set aside was made
for), or the promise below; a commission not yet diagnosed says "Not answered yet". Keyed on the ledger entry's fields
(`owes`, `promise`, all null for one not answered), never its words. A
calling back owed says "{object} to call back", the object being the entry's `left_with_you` (what the patron left with
the shop, article and all: "The mare's browband to call back").

A promise has one phrase, #1218: a verb, then the thing. The server gives it once, with its kind (`LedgerView.promise`,
`PromiseView`), and the card, the letting-go sheet and the day's-end and wait lists all use it. A keeping or a remedy is
named as content names it, and the card adds "owed" ("Kit's keeping owed", "Camphor ointment owed"). A releasing, a calling
back and a forgetting are "releasing the miller's girl's keeping", "calling back Moss, Hob's dog", "forgetting her
brother": the card capitalises the verb, and the sheet says "You promised Wat this work: releasing the miller's girl's
keeping" (`LetGoView.promise`). The thing is the ring's name, or, where the name begins with "The", the ring's
`in_sentence`; a forgetting's is its case's `named`. A releasing that lets out only part of a keeping says that part, in
its `card`'s `promise` ("letting out one of Maud's days"), which the loader requires, so it never names the whole. The page never lowercases a name. A calling back that left something
with the shop keeps its own card ("The mare's browband to call back"). `tests/api_counter_contract/wall_note/test_promise_names.py`
fails for a promise with no words and for a ring named "The ..." with no `in_sentence`.

## A night action the server would refuse at no cost is greyed

Owner, 2026-12-06, #647. A ring that misses the ask is refused at no cost (`slack`; `unreleased` for a releasing), so
the control is greyed rather than left live to shake. Unguided cases only: the guided First is unchanged. The threading
view sends the verdicts a tie-off holds on (`holds`, never what each leads to), and the page greys Tie off from those and
its own live reading.

- **Tie off** shows a line under the foot while it is greyed. With a place empty (every unguided threading, knots
  included, the count taken from the ring's length, #829): "Fill all {places} places to tie off. {n} {is|are}
  empty." It says nothing of the answer, so a knot's miss stays the asker's to answer. With a full ring
  that does not hold: "As it's threaded, this ring frees {name}. Tie off once it holds fast." or "As it's threaded,
  nothing holds {name}. Tie off once it holds fast." A full knot is never greyed.
- **The ring's status** reads a result only from a whole ring: an unguided ring with an empty place shows no status, never
  "held fast" at two of five places (#829). The partial reading is not shown in its place, because "not held" at a gap
  promises as much as "held fast" does, and each charm's caption already says what it does now. The guided First keeps its
  status as it was.
- **The End sheet** says a waiting customer "leaves unserved.", since "leaves." read as harmless (#829). A waiting trade
  keeps "leaves without trading." and a scene keeps its own line.
- **Unthread it** is greyed while the plan's status is not "released"; the status line beside the plan already says
  why, so it has no line of its own yet.
- **Renew** was already greyed from the listing's refusal; its frame now says why, keyed on the server's `refused` code:
  `not_night` "Rings are tied again at night." and `not_enough_hours` "Not enough of the night is left to tie it again."
  and `slot_closed` "Nothing more can be done tonight."
- **Light the bundle** was already greyed unless the plan forgets; the status line beside the plan says what burns that
  shouldn't or what the fire can't reach, so it has no line of its own.
