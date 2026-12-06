# Design: brewing, minigames and trade

Part of the design doc; the index is `docs/story.md`.

## Brewing, learning and trade

Brewing is the core system and everything else feeds it. Minigames are welcome where they fit the loop (Potion Craft's mixing map is the reference); nothing is timed or rewards fast clicking. A minigame here means a small game with no loop of its own: it works only through what feeds it and what it feeds. The plan per verb is below; [The Brewing Table](https://claude.ai/artifact/5TDS1JnQuVUQ8q4m13XUy9) has playable mock-ups. Its cases predate the story bible, so the game repo ports only its rules and solvers and re-authors the cases from the bible.

**Direction for the minigame redo (decided):** potions are a crowded genre, so only the front room is an apothecary (linctus, poultices, tonics). The back room's forbidden workings take folk forms: a hold is a ring of charms on a closed cord (shown on the back wall, sagging when it needs renewing), an asking a sealed witch bottle or a written charm put in the water, an unkeeping is unpicking the knots or breaking the seal, a forgetting is burning a bundle of bog myrtle or reed. The chart stays the shared core; only the short making step changes per form. Rule for every minigame, in the mock-ups and in the game: at most three rules active at the start, taught one per small warm-up, and the state shown in the picture itself (a loop of slack hanging off the cord, a bind visibly pulled tight, a lock as a stitch), with text only restating it. The first cord-tying mock-up had six rules and abstract counters, and the designer could not play it. The layered witch bottle is the best-received so far: each ingredient's one rule is stated, layers act on the layer beneath, and the bottle shows its reading live after every layer, so the challenge is solving the problem, never guessing what the tools do. Combinations are computed from the rules; writers write one line per outcome, not per combination, and a solver checks each case has few winning bottles and no shortcut. Its principles, not its shape, carry to the other workings, each with its own structure: keeping is a ring of charms acting on their neighbours, releasing a cascade of removals from a ring (both well received), forgetting a spread of fire through a bound bundle. Valid answers to a case must differ in something the player cares about, and any requirement a case will later test must be stated in the case and shown in the live reading as you build (e.g. "if someone added a feather: still holds"), never sprung on a later visit. Every multi-step working is plan, then commit: steps are pencilled in for free with a live reading after each, and the cost (sleep, years, memories) is paid only when the player commits. No minigame ever says "wrong answer": a combination that contradicts the player's own grimoire fails visibly in the fiction (the draught curdles, the bottle cracks) and costs a retry; anything that hangs together is made and given, and its effect walks back in. Playtest by the designer (mock-up v2): difficulty runs diagnosis, bottle, threading, unthreading (easiest first); fun runs bottle, diagnosis, threading, unthreading; all four count as fun minigames. So diagnosis is the everyday verb at almost every visit, the bottle the back room's regular craft, threading sparing (a keeping is a patron's turning point) and unthreading rarest. The difficulty slider is piece count (features, layers, ring places, charms in the chain), set per case and rising through the game; previews stay everywhere, so difficulty comes from the size of the problem, never from hidden information. No mechanic is introduced and then dropped: every working, once taught, keeps coming back through the whole game, with its piece count rising as the difficulty slider. The witch bottle (the calling back) was the most fun in testing, so it recurs most. Besides the patrons' big callings-back (Lettice and Jory, the drowned on flood night), regulars bring small ones, such as a dog that went into the fen, a lost ring or a voice. Each commission authors its own items and goal. The bottle's pull comes from the live reading: it says what it would call as each layer goes in, so trying things costs nothing and the puzzle feels intuitive. Any change to it, or to another working, keeps that. Decided after the v2 playtest: the four minigames (feature-table diagnosis, layered bottle, ring threading, cascade unthreading) are difficult but fun and fair, and are the game's minigames. Forgetting (fire through a bound bundle) is mocked too and passes, given visuals clearly unlike the cords. First cold test (a newcomer, 29 November): lost on all five, "couldn't read the text", "too much". Rule from it, following an earlier game's lessons: minigames teach by trying, not by text. Rules sit behind a toggle and show per piece on tap, and a refused action gets a visual pulse, never text. She liked the burning idea but said it made her head hurt from information overload: acceptable on a reference mock-up, not in the game. In the game, a minigame takes the work surface alone, shows only its pieces, the goal and the live result, reveals rules and readings on demand, and starts small (piece count) so the first of each kind is easy to take in. Second cold test, with first-time lessons: she followed "Tap a herb", lit the knocking, pressed Light it, and said "okay..?". A lesson that allows any action teaches nothing about cause and effect. So each minigame's first use is a tutorial puzzle worked into the story, tiny (three herbs, three ring places, two bottle layers) and fully guided: each step allows exactly one action, everything else dimmed and inert ("Tap the reed." "Light it here."), then one line ties the result to the action ("The fire ran along the reed and stopped at the moss."). Each following puzzle adds one idea and the guide steps back until the player plays alone. Most important: every guided step says why, in a few words. The phrases of the request that matter are highlighted and linked to the piece each points at ("the door" lights the Door herb), and each step names the rule that makes it necessary ("reed passes fire to everything tied to it, and her boy is tied to the door: cut this tie"), so the lesson walks the same reasoning the player will use alone later. When the puzzle is solved, the shop says so in one short line, in its own voice, and play goes straight on to the next thing. It does not walk back through the steps, which would only repeat what they just taught (owner, 1 December). The steps are guided the way the First puzzles are on [The Brewing Table](https://claude.ai/artifact/5TDS1JnQuVUQ8q4m13XUy9). A cold test on 30 November confirmed it: the puzzles that were less guided lost her. The workings first appear in the order of the bible's beats, one new working at a time, each with its guided first puzzle: diagnosis on day one, the keeping second.

- **Ingredients have properties you learn.** Each carries a few tags (warming, binding, sleep, memory, a forbidden one like hollowing). You start knowing common plants well; rarer ones, and ones never seen before, are learned by use and recorded in the grimoire. A remedy needs a combination of tags; diagnosis tells you which.
- **Brews are deterministic.** The same ingredients and steps always give the same result. Experimenting is uncertain only because you don't know the result yet, never because of a dice roll. Known tags preview the outcome before you commit. Chance appears only where the game says so outright, and only as an upside, such as a chance of a bonus, never a chance of failure: a missed chance in a skill game feels like being cheated. By default there is none, unless it fits the story.
- **Process steps spend time.** Grinding is quick, steeping overnight takes the night, distilling under the full moon waits for the calendar. That ties brewing to the slot and deadline economy.
- **The vessel is the form.** The same tags go into a draught, a charm, a ward or a candle, and the vessel decides who it touches and for how long. Non-potion magic needs no second system.
- **Forbidden ingredients carry hidden tags and a cost to you,** shown at the choice once you know it.

### Minigames by verb

| Verb | Minigame | Fed by | Feeds | Repeat fix |
| --- | --- | --- | --- | --- |
| Diagnosis | A feature table: the patient's marks are set against the conditions, and each mark rules conditions out; only the condition you name and its cure are checked, and the outcome plays out in the fiction | the customer, the grimoire | which tags the remedy needs | one case per slot; the same symptom can need different remedies in different contexts, so it never becomes lookup |
| Brewing (new) | A property map where the customer is the start point and each ingredient pushes in its tags' direction (superseded by the feature-table diagnosis in the minigame redo above) | diagnosis, known ingredients | a remedy, and a saved recipe | used only to discover a brew; once found it is saved |
| Brewing (known) | none: one click from the recipe book | saved recipes | time spent, the order filled | mastery shortens the hours |
| Knowledge | Hypotheses in the grimoire, never confirmed by the interface (Heaven's Vault) | experiments, partner's notes, patrons' secrets | what the map shows | confirmation arrives when the consequence walks back in |
| Arranging | Optional shelves with an order to discover (Wilmot's Warehouse), no fail state | free time | coziness; a hidden order on the partner's shelves can hold a clue | always optional |
| Sourcing | none: a decision (what to order, plant, trade for) | supply calendar, diagnosis | ingredients on hand | — |
| Trade | none: choose what a patron pays in | what you know of them | coin, favours, ingredients, secrets | — |

How the pieces join:

- **The map is the tag system drawn.** Tags are directions on the map. A known ingredient shows its arrow before you add it; an unknown one shows it after its first use. That keeps Potion Craft's tactile discovery and removes its guesswork.
- **The forbidden region is fogged and dark.** Back-room brews travel into the part of the map your partner's notes only half describe, so the threshold between the rooms exists on the map too.
- **Discover once, then never re-drive the route.** Potion Craft's most common complaint is the late-game repetition of known routes; its saved recipes and Atelier's auto-fill are the fixes that worked.
- **Every unknown property appears in at least two situations** before the game expects you to know it (Chants of Sennaar's fairness rule).
- **The returning customer is the feedback,** and it says which part was wrong: a failed brew comes back with a clue about the tag you misjudged, not a bare verdict (Golden Idol's makers found whole-puzzle right/wrong frustrated players).
- **No per-craft timing or button minigames** (Spiritfarer's drew "busywork" complaints).

### The twist: the map is the person, not the potion (superseded)

Superseded by the feature-table diagnosis in the minigame redo above, as are the first three points under How the pieces join, which describe the same map. Kept here for its ideas.

In Potion Craft every brew starts at the centre and travels to a fixed effect. Here, the customer is the starting point.

- **Diagnosis places them on the map.** Each symptom you read moves a marker toward where this person actually is: grief-sick, cursed, poisoned, bargained-with. Diagnosis and brewing become one chart.
- **The brew is the path from where they are to where they should be.** The same remedy that cures one person overshoots another, so the puzzle never becomes lookup.
- **Front-room ailments start in familiar places.** A common cold sits where colds sit, so saved recipes work and the cozy room stays quick. Patrons start somewhere new every time: bespoke work for the back room.
- **The thing in the marsh pulls.** In the dark region, routes drift toward the deep like a current. Strong forbidden brews use the pull; careless ones get dragged. The horror is never seen, only felt on the board.
- **Your partner's old routes show as faint trails.** Following one is learning from the person you lost. Some trails end abruptly.

Open: whether the moon or the season reshapes the map, so some routes open only on the full moon (ties to the calendar).

### Learning new magic: no skill tree

Knowledge is the progression, and the grimoire is the tree. You learn by:

- experimenting (deterministic results, written down);
- your partner's notes, found around the shop, each page a named technique (backstory in objects);
- patrons who pay in secrets, pages or rare ingredients;
- mastery: a brew you know gets faster.

A skill tree would be a second progression with no tie to the story, and the story choices are already the build.

### Trade: terms, not haggling

Haggling is a money mechanic, and money isn't the threat here; Potionomics also owns it. Instead, setting a price is a short story choice: a patron can pay in coin, a favour, a rare ingredient or a secret, and what you ask for says who you are becoming.

### Sourcing without leaving

The shop is a fixed viewpoint, so ingredients come to you: the forager, the market cart, customers trading, patrons paying in kind, and a herb bed visible through the back-room window. The afternoon slot spends time arranging these, never walking out the door.

