# Decisions: what the shopkeeper knows

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## What the shopkeeper knows is written once

The grimoire records a fact the first time it becomes true, with the day (weekday, date and month, as the ledger's short
days write it, so two entries weeks apart never read alike), and nothing removes it; a later entry may
cross out a guess or answer a gap, but the earlier entry stays on the page. An ingredient's tags are known from the
start for the herb bed's plants, which is all the shopkeeper knows on arrival (the story bible), and otherwise learned
the first time a making uses the ingredient up, or once a patron's paid secret about it is written ("Patrons pay on
terms"); a kept input is never "used". A tag not yet known shows as unknown,
never guessed. An entry keys on what it teaches: a fact about an ingredient is written when making first uses it
up, a fact about a recipe when that recipe is first made, a stopped make included (owner, 2026-12-01). Ebba's hand
misspells lightly, in a few ordinary words alike across her labels and margins, never in a name, a number or
anything a diagnosis or puzzle reads.

An entry may wait for an ending: `learned` a `when` on `ending`, as a scene's is, written once that ending is reached and
never in another. Day four's fact about Bryony's wedding keeps to the wedding; Ebba's line that the fen is lowest the nine
nights before Lady Day is the Nine nights ending's own entry, so it is never on the page for a player who will not walk it
(design session, #655). Such an entry carries `counts_when_learned`: until it is written it is no piece of its way's page,
neither a blank line nor in the count, so the page reads five of five on every route and a sixth appears only on that one.

## A case is recorded on its villager's page

When a diagnosis visit has a result, its villager's grimoire page gets one entry in the shopkeeper's hand: the day,
what was asked, the condition named, what was done, how it went, and, when the outcome's reply `meets` the real
problem and names no misread row (below), "That was the real trouble." A case that lapsed, was let go or turned down, or whose owed work
lapsed, keeps what was asked and says "Not seen to." and nothing more. It is a notebook, not a form: what was done is
each answer's own past-tense phrase ("Asked her about the door."), so the verb fits every kind of answer with no
per-kind logic. There is no separate Cases section, page kind or view (owner on #85, the same call as #214).

The record is an ordinary entry, `learned` `{"case": visit}`, written once and dated like every other; its `text` is
what was asked and its `went` says how each outcome went, one short line per outcome. The rest is read from fields:
the condition and remedy from `State.diagnosed`, recorded at the serve because a case's remedies may share an
`outcome` id and the result alone cannot name them; the condition's name from the case's public table and the
answer's phrase from its remedy's `did`; the real-trouble line from the reply's `meets`. Every word the record shows
is content (the shared ones in the grimoire's `record`); the server composes the lines and the page only draws them.
Once any record exists, every diagnosis visit must have exactly one, and every answer of a recorded case a phrase.

- **Rejected:** one hand-written entry per outcome keyed on the beat's result. It would repeat the condition and
  remedy names already authored in the case, and drift from them; composing keeps the names in one place.
- **Rejected:** deriving what was named and given from the outcome id. The case format lets remedies share an outcome,
  and a remedy listed under two conditions gives the same outcome for both.

## A wrong answer names the misread row

A record of an answer the truth did not stand behind carries one more line, straight after `Found:`, naming the rows the
named condition shows the other way from the customer's truth (design session, #754). Both are fields of the case: the
rows are `Diagnosis.misread(condition)`, the case's markable rows where the condition's `has` is the opposite of its
`truth` (`clashes`), and the condition's name is the one `Found:` already carries. A condition the truth leaves standing
has no such row, so no outcome id or word is read to tell a wrong answer. The line is about the condition against the
truth, not about the player's pencil: marks live on the page and never reach the server, and a row the player left unmarked
is as misread as one marked wrong. One row reads `"{row}" was Yes. {Condition} needs No.`; a row a keeping shows adds
`and {ring name} shows it`; two rows read `"{row1}" was Yes, and "{row2}" was No. {Condition} needs both the other way.`
Yes and No are written as the table's cells show them. There is no pronoun. The three templates, and the Yes and No
words, are `record` words in `grimoire.json`; the load check refuses a template that does not use exactly its fields, and a
condition that shows more than two rows the other way (`too_many_misread`), since the line names at most two. Today 153 of
the 202 servable wrong answers misread one row and 49 two. A row that only shows an earlier record (`family`) is never
marked, so it is never named.

- **Rejected:** carrying the player's marks on the serve command, to name the rows they marked wrong. It changes the save
  log and would be silent for a player who answered without marking.
- **Rejected:** naming only the first of two rows. It would leave a player who misread the second one unnamed.

A record carries one verdict, not two (design session, #1210): when it names a misread row it leaves out the real-trouble
line, since a reply can meet the real problem while the answer given was one the truth did not stand behind (Wat's kit
renewal, "Tell him it isn't due"), and the page would say wrong and right at once. The line reads "That was the real
trouble.", true whether or not the answer was the one asked for. No trust changes: the reply still meets the real
problem.

## The name is earned by a recipe in the shopkeeper's own hand

Until the player has earned it, the regulars call them by what a line's span authors ("address"); from then on the
span says the player's name (story bible, "You and Ebba"). The trigger is a fact about the recipe: a recipe has an
`author`, `"ebba"` (in her book, the default) or `"you"` (worked out by the shopkeeper), and the first time a reply
concludes by handing over a remedy whose recipe has author `"you"`, the name is earned (`app/gotobeds_app/engine/standing/you.py`). Nothing is
hand-marked on a reply, so there is one field and nothing to keep in step with it. The mortar's recipe card says which
hand it is in, and the page draws Ebba's recipes in her slanted hand and the player's in their upright one, as the
grimoire does (there Ebba's is also set in another face, `docs/decisions/presentation.md`).

The beat has two routes, since a beat meant to be reached needs at least two (owner, 2026-12-01). The common one is
Josiah's cough from the river fog on day 30, a cart day: Ebba's book has honey and hot water for a cough and nothing
for this one, so the fog syrup is the shopkeeper's own recipe, known from that morning, and its grimoire gap on his page
is answered when it is first made. The other is Maud's angelica draught on day 185, which Ebba never made because Maud
was called back with the dropsy stopped. Whichever is handed over first earns the name and the other just serves. Both
visits are placed on fixed days with no `when`, so a run reaches the name whatever the patrons' states, and a run that
turns Josiah down still reaches it in August (`app/tests/sim_contract/test_own_hand.py`).

- **Rejected:** a flag on the reply (`off_book`). It said the same thing as the recipe a second time, and a reply could
  be marked while its recipe was Ebba's.
- **Rejected:** earning it at a concluding serve with no remedy. A serve that hands nothing over has no recipe to ask.
