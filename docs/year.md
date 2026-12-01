# The year

Where every patron visit and regular falls, from Candlemas (day 1, a Monday) to Martinmas (day 283). It is the plan a
content draft fills: a visit is written for its slot here, then placed in `days.json` on the day this table gives, and
its row's beat becomes the visit's id. `app/tests/content/test_year_plan.py` holds the two in step: a visit placed in
`days.json` must have a row here, on the same day.

The story bible's Story tab sets the patrons' visits, their order and deadlines, and the fixed dates; this file only
puts them on days. Where the bible and this table differ, the bible wins and the table moves.

## How it is laid out

- **Chapters, with skips between them.** Each chapter is an arc that ends on a day with `ends_arc` and its `skip_line`;
  once the ledger is empty, the next night's dawn skips to the next chapter (`decisions.md`, "Every played day is
  worth playing"). Inside a chapter, days with nothing open pass on their own.
- **Fixed dates use `day`; a visit tied only to the patron's last one uses `after`.** A fixed date is a feast, the
  nine nights, a weekday the visit names ("by Sunday", "Friday's cart"), or a crossing that depends on two visits
  landing together. Anything else follows its patron's previous beat with `{"after": {"beat", "days"}}`, so it moves
  when that beat moves.
- **A fork is a `when`.** A visit that comes only after an earlier result names the beat and the states it waits on,
  and is placed past that beat's due day plus the certain days (`content/when_checks.py`'s `when_too_soon`).
- **Regulars ride along.** A regular, a rumour or a sign never earns a played day; each is listed on a patron's day.
- **The workings arrive in the bible's order**: keeping (Wat, day 10), releasing (Abner, day 29), forgetting (Lettice,
  day 32), calling back (Wat's offer, summer).
- **A deadline never falls in a slot the player can't act in.** A commission's due day, and every day of its window
  that its work needs, lies outside closed slots; the nine nights close the back room, so night work placed before
  them falls due by day 42 (the closed-slot deadline invariant, issue to come). A ring may fall due on a closed night:
  that marks it slack, not lapsed.
- **Offers key on trust bands through `when`** (#78 adds the band), not on a trust number.

"Night work" says what a visit asks of the back room: a keeping, release, forgetting or calling back takes a night, and
a release also costs the next morning. "Counter" means the real problem is met at the front counter. "Fills it" is the
issue that writes the slot.

## The table

### Week one: days 1 to 7 (built)

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 1 | Mon 2 Feb, Candlemas | Bryony 1: `bryony_gran_tired`; Wilf's eels, `wilf_eels` | 12 | counter | day | built |
| 2 | Tue 3 Feb | Josiah's cart, `josiah_cart`; Wilf's eel dare | | | day | built |
| 4 | Thu 5 Feb | Bryony 2: `bryony_tom_cough` | 3 | counter | day | built |
| 7 | Sun 8 Feb | The walk to the third post. Ends the arc | | | day | built |

### Lent: days 10 to 42

Wat and Lettice open their arcs, Gran is kept or not, and everything builds toward the nine nights.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 10 | Wed 11 Feb | Wat 1: `wat_kit_renewal`. Bryony's gossip: Jory went into the marsh on Lettice's wedding night | 3 | keeping | day | built; gossip #73 |
| 15 | Mon 16 Feb | Lettice 1: stop the dream before the anniversary; really guilt, the door. Ebba's label on her sleep tea. Hob's sweet churn | 6 | counter | day | #73; Hob #97 |
| 22 | Mon 23 Feb | Bryony 3: `bryony_keep_gran` | 7 | keeping | after the walk, 15 | built |
| 25 | Thu 26 Feb | Lettice 2: Jory's coat, which burns only if she said what she did | 4 | counter | after Lettice 1, 10 | #73 |
| 29 | Mon 2 Mar | Abner 1: make Maud sleep before his Coldhythe job; really a release, the first. Its preview says it sleeps through the next morning | 4 | release | day | #80, #79 |
| 30 | Tue 3 Mar | Lettice 3: her son sleepwalking toward the causeway; really the man in the reeds. Due by Sunday | 5 | counter | day | #101 |
| 32 | Thu 5 Mar | Lettice 4: make her forget her brother before her son's birthday, Sunday 15 March | 10 | forgetting | day | #101, #100 |
| 36 | Mon 9 Mar | Wat 2: Mother Sedge's three rings, one kept for the wrong reason. Wilf's eels dead, the week after the first release (when Abner 1 released) | 2, 4, 6 | up to three keepings | day | #83; eels #80 |

### The nine nights and Lady Day: days 43 to 54

The calendar closes the back room from 16 to 24 March, so nothing is worked at night until Lady Day.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 52 | Wed 25 Mar, Lady Day | Bryony's wedding day: she marries Tom, or doesn't (when on Bryony 2's result). Gran's ring fell due last night, the eve of the wedding. Nan in for linctus: her knees, if kept | | renewing Gran's ring | day | #91, #98 |
| 54 | Fri 27 Mar | Jory knocks at the inn, eleven years drunk, and Lettice doesn't know him; sober him by Sunday for the cart (when Lettice 4 forgotten). Bryony brings the basket. Ends the arc | 2 | counter | day | #101, #91 |

### Easter to the May fair: days 71 to 89

Gran's fork, Wat's question about Kit, and the fair.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 71 | Mon 13 Apr | Bryony 4, not kept: Gran has died; keep the cottage as she left it through the funeral (when Bryony 3 not kept) | 3 | keeping | day | #91, #98 |
| 75 | Fri 17 Apr | Agnes walks up the causeway, the day after the funeral (when Bryony 3 not kept) | | | after Bryony 4, 4 | #98 |
| 80 | Wed 22 Apr | Bryony 4, kept: Gran at the back step, wanting it undone before the May fair (when Bryony 3 kept) | 9 | release | day | #91 |
| 81 | Thu 23 Apr | Wat 3: something to let Kit grow while kept; really only a release, and Kit asked. Cobb's April count of the Saltcote children | 5 | release | day | #95; count #92, #98 |
| 89 | Fri 1 May, May Day | The May fair: Kit as he was or growing, Gran there or not. Bryony's offer, if she trusts you and never asked. Ends the arc | | | day | #91, #95 |

### Summer: days 120 to 215

The long quiet: Abner's slow work, the offers, and the calling back taught and used.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 120 | Mon 1 Jun | Lettice's offer: the two cups, if she trusts you. Ivy Pask can't picture her husband's face | | | day | #101; Ivy #97 |
| 125 | Sat 6 Jun | Abner 2: let Maud remember one yesterday by their anniversary, Friday 12 June; really a partial release | 6 | release | day | #90 |
| 150 | Wed 1 Jul | Wat's offer: how to call someone back, if he trusts you; otherwise Josiah's word that he teaches in Coldhythe | | calling back (its First) | day | #95, #99 |
| 162 | Mon 13 Jul | A regular's calling back: a dog gone into the fen (when Wat's offer taught) | | calling back | after Wat's offer, 12 | #99 |
| 176 | Mon 27 Jul | Abner 3: one grey hair, one new opinion; the dropsy comes back. Due by Lammas | 5 | release | day | #90 |
| 185 | Wed 5 Aug | Abner can't get the words out: Maud is cross about the gate (when Abner 3 released). A regular's calling back: a lost ring | | calling back | after Abner 3, 9 | #90, #99 |
| 215 | Fri 4 Sep | Abner's offer: Ebba's route and her last words to him, if he trusts you; otherwise Hob says he follows Maud out each morning. Amos's pear, and what Ebba meant by her list. A regular's calling back: a voice. Ends the arc | | calling back | day | #90, #94, #99 |

### Autumn: days 240 to 283

Kit's ring falls due at Michaelmas (29 September, day 240) on the wall, not as a visit.

| Day | Date | Beat | Due | Night work | Placement | Fills it |
|---|---|---|---|---|---|---|
| 246 | Mon 5 Oct | Wat 4: Kit coughing through the keeping: Saltcote on Friday's cart, or an easy end | 4 | keeping, or counter | day | #95 |
| 276 | Wed 4 Nov | Abner 4: let Maud keep changing for good, or give her back to the water. Due by Martinmas | 7 | release | day | #90 |
| 283 | Wed 11 Nov, Martinmas | The ending. "Nine nights" instead plays at the next year's nine nights: an ending leaves the ledger empty, so the chapter skip from Martinmas to 16 March cheats nothing | | | day | #104, #105 to #111 |

## Where demand beats the nights

The design doc's "Commissions" wants more work offered than there are nights. The table makes that true only in
autumn, keeps March tight, and eases off in April on purpose.

- **The fortnight before the nine nights (days 29 to 42).** Abner's release (due day 33), Lettice's forgetting (due
  day 42) and Mother Sedge's three rings (due days 38, 40 and 42) all want nights before the back room closes. That is
  five jobs for fourteen nights, so this window is tight rather than over: the release costs a morning, Sedge's first
  ring gives two nights, and a forgetting left late meets Wat's week.
- **Michaelmas to Martinmas (days 240 to 283).** Kit's ring falls due on day 240, Wat's last visit wants an answer by
  day 250, and a player on Abner's way spends autumn nights on Ebba's release. Mother Sedge's two kept rings fall due
  each year on the dates #83 gives them; set in early October, their renewals land in this window too.
- **April (days 71 to 89) is the breather.** At most two releases are owed across nine nights. Each costs the next
  morning, so the nights before days 81 and 89 are the ones to avoid; the nights themselves are not short.
