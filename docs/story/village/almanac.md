# Village bible: the almanac

Part of the village bible; the index is `docs/story.md`.

## The year in Mardle

### Reading the calendar

- The game opens on Candlemas, Monday 2 February (day 1), not late January (`calendar.json`, `first_day`). The weekdays below are the calendars the engine reads; the page never shows a year. Ebba walked out on 9 March three years before day 1 (`book.json`, `went`).
- Weather comes from `calendar.json`: write a line's weather from the day's id, never from this file's month summaries. Its "fog" covers most mornings all year; in summer read it as river mist that burns off before the morning is out, in winter as fog that sits all day.
- The water mark numbers below are the free-running series (`calendar.json` water, from 58 on the last Saturday before day 1). The engine moves the mark in whole inches. The player's keepings stick it, so quote a number only from game state. The church door shows the week as moved or still, and a run of still weeks is counted up.
- There is no clock. The game has three slots, morning, afternoon and night, so no line gives an hour of the day. Light is described by which slots are dark.
- Moveable feasts were computed from the Easter date for each year and checked against the engine's weekdays.

The game's seasons, which news lines and pool visits key on:

| Season | Days (year one) | Dates |
| --- | --- | --- |
| winter | 1-13, then 303-333 | 2-14 Feb, then December |
| thaw | 14-72 | 15 Feb - 14 Apr |
| green | 73-180 | 15 Apr - 31 Jul |
| harvest | 181-302 | 1 Aug - 30 Nov |

Fixed points used throughout:

| Day | Date | What |
| --- | --- | --- |
| 1 | Mon 2 Feb | Candlemas; first morning; Coldhythe's Candlemas market |
| 16 | Tue 17 Feb | Shrove Tuesday: pancakes, and Amos's handbell for them |
| 17-20, 23-24 | 18-21, 24-25 Feb | snow |
| 21 | Sun 22 Feb | Lettice's wedding anniversary, eleven years |
| 30 | Tue 3 Mar | Josiah's fog syrup: on the common route, the first recipe handed over in your own hand |
| 36-37 | Mon 9 - Tue 10 Mar | the last of Mother Sedge's chimney smoke; Josiah finds her door open on the Tuesday |
| 42 | Sun 15 Mar | Mothering Sunday |
| 52 | Wed 25 Mar | Lady Day; rents and tenancies change hands; the day of Bryony's wedding |
| 63 | Sun 5 Apr | Easter Sunday |
| 69 | Sat 11 Apr | Nan dies, unless she was kept |
| 74 | Thu 16 Apr | Nan's funeral (not a played day; reported on day 75) |
| 75 | Fri 17 Apr | Agnes walks up the causeway |
| 81 | Thu 23 Apr | St George's day; Cobb's Saltcote count |
| 89 | Fri 1 May | May Day and the May fair |
| 112 | Sun 24 May | Whitsun |
| 142 | Tue 23 Jun | Midsummer Eve: bonfire on the staithe green |
| 162 | Mon 13 Jul | Hob tells you Moss went out |
| 181 | Sat 1 Aug | Lammas; harvest season begins |
| 215 | Fri 4 Sep | Amos's pear (shipped) |
| 240 | Tue 29 Sep | Michaelmas; rents again; the Michaelmas vestry |
| 251 | Sat 10 Oct | new moon, the darkest nights of the autumn eel run |
| 261 | Tue 20 Oct | Amos's visit about the street's silence; Josiah's shawl (shipped) |
| 277 | Thu 5 Nov | Bonfire night |
| 284 | Thu 12 Nov | the ending is decided; the Martinmas lines (pig killing, Ivy in grey) ride this entry, keyed on beat ids |
| 296-299 | 24-27 Nov | snow |
| 344 | Mon 11 Jan | Plough Monday, second winter |

Josiah's cart on Tuesdays and Fridays, Coldhythe market on Mondays, Cobb on Thursday mornings, the chalk on Saturdays. A beat keys on a beat id with a `riding` entry, never on a date; dates here tell a writer where a thing falls on the common route.

### News lines by season

The shipped pool reuses one `_news` line per complaint across every season, so a regular says the same nine sentences from February to November. The village files write news **per season**, so a thread can move on: each season's text is a new line id carrying a `when` on season, so behaviour keys on the field. The news lists in each villager's file follow these rules:

- **At least two news lines per season, per regular, are about their own work, kin or the village's year**, and pay off in something ordinary. Each regular also has **a feast line**: a feast taken as a pleasure. Lines are tagged *ordinary*, *feast*, *thread* (sets up or pays off a beat) or *marsh*, so the balance can be counted. The marsh never outnumbers the ordinary in any one person's season.
- A lore line is the tail of an ordinary visit, never its first beat.
- Pool news names neighbours as the shopkeeper knows them after nine years ("Amos", "Lettice"), never by role.

## The years before day 1

Counted back from day 1, Candlemas, Monday 2 February; the page never shows a year. Dates already fixed by the bible, a ruling or a shipped line are marked (canon); the rest are proposed.

| When | What |
|---|---|
| ~70 years before | Hester Gotobed, Ebba's grandmother, starts selling remedies from the front room of the house that becomes the shop |
| 84 years before | Nan Teale born in Mardle (canon: 84) |
| 62 years before | Abner Thew born in Mardle (canon: 62) |
| 49 years before | Agnes Teale born at Saltcote |
| 44 years before | Mother Sedge born in Coldhythe (canon: 44) |
| 42 years before | Abel Teale, Nan's son and Bryony's father, born at Saltcote (canon) |
| 40 years before | The sickness at Saltcote. The children are kept as it comes up the causeway, before they fall ill; Agnes, 9, is among them, and Nan, 44, is one of the parents who asked. Nan comes home to Mardle with Abel, a toddler (canon). The work is banned |
| 38 years before | Abner, 24, marries Maud, 12 June (canon: anniversary Friday 12 June) |
| 37 years before | Ebba Gotobed born; Lettice Gedney (later Crane) born the same spring |
| ~35 years before | Maud asks Hester Gotobed to keep a sickly baby through a winter. The keeping lapses and the baby dies (canon) |
| 34 years before | Wat Fenner born (canon: 34) |
| 33 years before | Jory Gedney, Lettice's brother, born |
| ~27 years before | Mother Sedge, 17, takes on her teacher's rings (`docs/story/village/mother-sedge.md`, "Mother Sedge") |
| 25 years before | Jory, 8, is kept through a winter fever by Mother Sedge, 19, at his mother's asking (canon that it happened) |
| 24 years before | Jory's ring goes slack in spring; the fever comes back weak and he grows on, tied |
| 18 years before | Bryony born, 11 May (canon: day 99 is her eighteenth birthday) |
| 13 years before | Wat, 21, marries Sukey |
| 12 years before, summer | Kit born (canon) |
| 12 years before | Bryony's mother dies of the ague; Bryony is 6 (canon) |
| 11 years before, 22 Feb | Lettice marries Ned Crane; that night she bolts the Bells' door and Jory walks into the marsh (canon: eleven years, her wedding night) |
| 10 years before, Lady Day | Lettice's son Jory born (canon: his birthday is Lady Day) |
| 9 years before, summer | The shopkeeper comes for one summer and stays (canon). Ebba first takes Bryony, 9, picking in the marsh (canon: "Ebba showed me it when I was nine") |
| 7 years before, March | Sukey dies of a wasting cough; Kit is 4 |
| 6 years before | The mare drowns in the winter floods; Wat calls her back himself (canon: six years). Ned Crane dies of the ague that autumn (canon) |
| 5 winters before, January | Maud, sick with dropsy, walks into the marsh (canon) |
| that autumn | 12 October: Ebba calls Maud back. Abner mended the gate the week before (canon) |
| 4 to 3 winters before | The shopkeeper's marsh fever; Ebba keeps them, and the water mark sticks at 58. Kit's first bad cough, treated by Ebba (her label) |
| 3 years before, 9 March | Ebba walks out past the third post (canon: `book.json`) |
| spring after Ebba went | Cobb posted to Mardle's Thursdays (canon) |
| 3 years before, November | Kit, 9, kept by Mother Sedge (canon: kept two years) |
| first winter after Ebba went | A gale brings the shop sign down. The shopkeeper paints it again, copying her letters, and it comes out in their own hand (`docs/story/village/shopkeeper.md`, "The nine years before") |
| last summer, late August | Nan tells Bryony she'd like to see her married; Bryony says yes to Tom at the harvest supper the week after |
| last Martinmas | Mother Sedge ties the miller's girl's ring (canon) |
| last Christmas | Kit asks Wat to stop the keeping (canon) |
| day 37, Tue 10 March | Josiah finds Mother Sedge's door open (canon) |

## The months

### February (year one: days 1 to 27)

Weather, water and light: fog every morning, lying all day on most, except one clear morning, Sunday 8 February (day 7), the walk to the third post. Snow 18 to 21 and 24 to 25 February. The water is near its highest of the year and still climbing, about an inch a week: 59 on the first Saturday, 62 by the last. The washes (the flood meadows between the river banks) are under water. Dark when the shop opens and dark again before the afternoon is out; a little longer each week.

Work: reed cutting in the beds north of the causeway, from first light, the cut reed stood in bundles and dragged out on sledges over the frozen ruts or poled out by boat. The cutters work the parish's common beds for themselves and sell by the bundle (Tom Reeder among them, selling to Abner Thew). Threshing in the barns with flails. Osier cutting at Abel Teale's holt (the willow beds below the churchyard): rods cut, bundled and stood butt-down in water to keep. Fowlers out on the mere before light for duck, teal and wigeon. Eels lie in the mud in the cold, so the only eels are from glaives (eel spears), worked from a boat through soft mud, and Wilf's trap. Dyke-clearing after each flood. Lambing starts at the end of the month.

Feasts and church days: Candlemas, Monday 2 February: candles carried in church and taken home; the last of the Christmas greenery must be out of the house by Candlemas Eve, and Mardle burns it rather than throwing it out. St Valentine's Eve, Friday 13 February (day 12, a played day) [under]: "Jack Valentine" knocks on doors after dark and leaves a small present on the step, and nobody is there when the door opens (a Norfolk custom with late records; how far it reached into the fen villages at this date is a guess). Shrove Tuesday, 17 February (day 16): pancakes. Elsewhere a church rings a pancake bell in the morning; Mardle's bell is in the mere, so Amos rings his handbell at the church door and children run past it with pans. The handbell's ordinary uses reach the screen through Amos's feast line and Wilf's pancake line (`docs/story/village/amos.md`, "News he'd carry", and `docs/story/village/wilf.md`, "News he'd carry"). Ash Wednesday, 18 February: Lent begins. Lettice ties the black ribbon on the Five Bells' sign (shipped: every February; eleven Februaries now). She gives no reason, and the street ties it to her wedding night, whose anniversary is Sunday 22 February (day 21).

Food: salt pork and bacon from the autumn's pig, the last of it; dumplings; pease pudding; potatoes and swedes from the clamp; eel stewed or in a pie when there is any; wildfowl, duck and teal; pike from under the ice; pancakes on Shrove Tuesday, then a lean Lent with salt fish and less meat; small beer.

What ails people: chilblains on the reed-cutters' and washerwomen's hands and heels, from wet cold; chapped hands and cracked knuckles from reed and frost; reed cuts that fester, because the cutters work wet; chesty coughs in every house, from fog, damp walls and smoke from turf that won't draw; rheumatism and stiff backs in anyone over forty, worst in the fog; sprains from the ice; a stomach chill from bad stored food late in the winter. Old men's chests.

Market and carter days: Josiah's cart Tuesday and Friday (Tuesday 3 February is day 2). Cobb on Thursdays. The chalk Saturdays. Coldhythe's market is on Monday, so Tuesday's cart brings the market's news and what Mardle bought there (Hob's red heifer comes down behind it on day 2).

Details a line could carry:

- Snowdrops in the churchyard grass on Candlemas, which old people call Candlemas bells. [show]
- Half the turf stack gone from beside every back door (the Candlemas saying is under Sayings). [show]
- Brown reed bundles stood up to dry against the north side of the Five Bells, and reed dust on the shop floor (the shipped sweep line). [show]
- A sledge of reed squealing on the frozen ruts (shipped), and the reed-cutters' fires on the north bank of the reed lode at their dinner, where they warm their hands. [show]
- A present on a doorstep on Valentine's morning with nobody to own to it; a child jumping out of the next doorway. [under]
- Ashes thrown on the ice outside doors (shipped), and the black ribbon on the inn sign. [show]
- Pancake batter in a jug on a sill to keep cool; a boy losing a pancake in the road (shipped). [show]
- Skeins of geese flying north up the fen at the month's end (shipped thaw line). [show]

In the game this month [under]: Bryony's first two visits, Wilf's cold eels, the first clear morning and the walk, Wat's first visit (day 10), Lettice's dream (day 15), Hob's sweet churn (day 15), Bryony asks for Gran's keeping (day 22), Jory's coat (day 25).

### March (days 28 to 58)

Weather, water and light: rain 3 to 7 and 14 to 17 March, and from 28 March into April; fog between. One clear morning: Monday 9 March (day 36), the anniversary of the morning Ebba walked out. The water turns and begins to fall, about an inch a week: 61 on the first Saturday, 58 by the last. The washes stay flooded. By the month's end it is light before the shop opens and through the afternoon; by Lady Day day and night are even.

Work: the end of reed cutting; reed must be off the beds before the green shoots come, by the end of March or early April. Thatching starts again in dry spells (Abner is on a Coldhythe roof this month). Dykes and lodes are cleared and banks mended after the winter floods. Late in the month the sluice doors are drawn for a few nights to let the winter water off the washes, and the shallows north of the causeway, out along Ebba's way, drop as low as they go all year while the river at the staithe post still stands high. [under: this is why the nine nights fall in March though the chalk is near its top. The timing is invented; fen sluices were worked this way.] Ploughing and sowing on the clay rise: beans first, then oats and barley. Lambing. Osier rods stood in water. Wildfowling ends with the month. Fowlers mend punts.

Feasts and church days: the nine nights, 16 to 24 March, ordinary nights in year one, which only Ebba's notes and Bryony know about. Mothering Sunday, 15 March (day 42): servants and grown children walk home to their mothers with a simnel cake. Lady Day, Wednesday 25 March (day 52): a quarter day, when rents fall due and hired men and tenants move house, so carts of furniture go along the Coldhythe road. It is the day set for Bryony's wedding and young Jory's birthday. The wedding falls in Lent, which old people don't like (Sayings). Palm Sunday, 29 March: Mardle has no palms, so people carry willow with the catkins on (they call it palm) from Abel Teale's holt.

Food: Lent fare, salt herring by the cart, eggs coming back as the hens lay again, the first nettles (Bryony brought them, per Ebba's note on 8 March), watercress, simnel cake on Mothering Sunday, the wedding cake Tom's mam has ordered. The last of the clamp.

What ails people: chesty coughs lingering past their welcome; dry coughs from the reed dust at the end of the cut; rheumatism in the rain spells; strained backs and sprains from ploughing and from banking work; stomach chills from the lean end of winter and from stored food on the turn; festered cuts on hands in and out of the dykes. Ague comes back to people who had it before (the old "spring ague"): a shaking fit, then a sweat, then a clear day, then the fit again, every other day. That every-other-day rhythm is what tells it from a chill. [under]

Market and carter days: as February. Lady Day is a Wednesday, so the house-moving carts travel the day before and after.

Details a line could carry:

- Pussy-willow catkins in a jar on a cottage sill, yellow dust on the sill under them. [show]
- Lambs in by the fire through the wall (shipped); a ewe pulling the moss off the step (shipped). [show]
- A cart piled with a bedstead and chairs going through on Lady Day, a dog walking under it. [show]
- Men going out with spades to the dykes, arguing about how high the water stood last week (shipped). [show]
- The banns read in church: people coming out of church talking about Bryony and Tom. [show]
- Coltsfoot on the dyke banks, yellow before it has any leaves. [show]
- On 9 March, the clear morning, people in the street keeping their eyes on the street. [show]
- A bittern booming in the reed beds after dark from the middle of the month, a deep note like someone blowing over a bottle. Fen people call the bird a butterbump. [show]

Mother Sedge [under]: her chimney smoke and the broth basin Josiah's sister leaves on her step appear in lines only up to day 36 (Monday 9 March, when the basin is still full on the step). Her door is found standing open on Tuesday 10 March (day 37; told on day 40). After that the basin sits unwashed on the step, and Ivy has one oblique line about it.

In the game this month [under]: Lettice's son sleepwalking (day 30), Josiah's fog cough, Abner's first visit (day 31), Bryony's friend who can't sleep (day 37), Mother Sedge's three rings (day 40), Lettice's forgetting (day 41), Bryony and Tom again (day 46), Bryony tells you she called it off (day 54).

### April (days 59 to 88)

Weather, water and light: rain to 2 April, 9 to 12 and 22 to 27; clear mornings 6 and 19 April; fog otherwise, lifting earlier. The water falls two inches a week: about 56 on the 4th, 50 by the 25th. The washes drain and show grass. Light through the morning and the afternoon, the evenings lengthening fast.

Work: turf cutting begins on the turf fen: turves cut with the long spade, set up in little stacks to dry. Sowing on the rise. The cattle stay on the home paddocks until the washes dry. Thatching in earnest. The osiers sprout in their water pits. Elvers (baby eels) come up the river on spring nights and are scooped out in sieves at the sluice. Plovers' eggs gathered on the wet pasture. Spring cleaning: bedding put out to air on hedges.

Feasts and church days: Good Friday, 3 April (day 61): hot cross buns. Other parishes hang one Good Friday bun from the beam for the year, because it never goes mouldy; nobody in Mardle does. Potatoes and beans are planted on Good Friday. Easter Sunday, 5 April (day 63): new clothes if there are any; the curate takes the Easter offering. The Saltcote count: Thursday 23 April (day 81), St George's day. Cobb drives his trap, drawn by a grey cob, out along the Saltcote road after his call at the shop, and is back the same evening.

Food: Easter eggs dyed in onion skins; the first lamb at Easter for those who have it; eggs in quantity; elvers from the sluice; watercress; plovers' eggs for anyone who can get them.

What ails people: spring ague as March; coughs that hang on; stiff backs and blistered hands from the turf spade and the plough; sprains; chapped hands in the wind; stomach upsets from the first green stuff eaten greedily. Nan's April is the month the bible gives her death, if she was not kept.

Market and carter days: as February. Good Friday falls on a carter day.

Details a line could carry:

- Turves stood up in rows like little houses along the turf fen to dry. [show]
- A boy with a sieve and a bucket at the sluice after dark, the bucket full of elvers like grey thread. [show]
- Kingcups (marsh marigolds) in the ditches. [show]
- Snipe drumming over the wet pasture in the evening, a bleating sound from the air. [show]
- The first cuckoo from about the 15th (shipped green line), and someone shouting back at it. [show]
- Feather beds hung over hedges and gate rails to air. [show]
- Cobb's trap going out along the Saltcote road on St George's day, his satchel on the seat beside him, and back at dusk. [show]

In the game this month [under]: if Nan was not kept, she dies Saturday 11 April (day 69) and is buried Thursday 16 April, and Agnes walks up the causeway the day after (day 75). The cottage keeping. The count on day 81 reads forty, or forty-one if Nan was kept. No count line mentions Kit: his only road to Saltcote opens in October.

### May (days 89 to 119)

Weather, water and light: May Day, Friday 1 May, clear; clear again on the 28th; rain 6 to 9 and 18 to 22; mist on other mornings, gone before the morning is out. The water falls two inches a week: 48 on the 2nd, 40 by the 30th. Light long before the shop opens and well into the evening.

Work: turf cutting at its height; osier peeling at Abel's in May when the sap rises and the bark slips: rods pulled through a brake (an iron fork) and the white rods leant against walls to dry. Abel weaves; Bryony strips willow and won't weave. Sheep washed in the lode and shorn at the month's end (shipped shearers). The cattle go out onto the washes once they are dry, by boat or ferry across the river. Hoeing on the rise. Sedge cutting starts late in the month.

Feasts and church days: May Day, Friday 1 May (day 89): the May fair, with a maypole and ribbons, stalls, a pedlar or two, Wat's horses, children carrying May garlands from door to door for pennies and eggs; nobody brings may (hawthorn blossom) indoors, and Ebba never had it in the shop (shipped). Bryony's birthday, Monday 11 May (day 99). Ascension Day, Thursday 14 May. The parish walks the bounds at Rogationtide, on the Monday before Ascension Day (11 May, day 99), and Amos finds the boundary stones. Whitsun, 24 May (day 112): a holiday from work, new ribbons for those who can, cake. Oak Apple Day, 29 May: an oak sprig in the hat, or be stung with nettles by the boys.

Food: the first green peas and salad stuff late in the month; gooseberries for fool; new cheese; curds and whey; eggs; eels again as the water warms and they come up out of the mud, fried or stewed; Whitsun cake.

What ails people: "the sneezes" or a "hay cold" for the unlucky (the name hay fever comes later than this world); blistered and festered hands from osier peeling and the turf spade; sprains from the fair (wrestling, jumping the lode); stomach upsets from fair food and green fruit; the first midge bites; ague's spring fits ending. Children with summer colds.

Market and carter days: as before; the fair day is a Friday, so Josiah's cart comes in full and stays all day.

Details a line could carry:

- Ribbons on the maypole after the fair, staying until the rain takes them (shipped). [show]
- White peeled osier rods leant against cottage walls to dry, bright as bone. [show]
- Children at the door with a garland on a stick, a doll in the middle of it under a cloth. [show]
- Sheep being washed in the lode, men waist-deep pushing them through one by one. [show]
- Cattle swimming behind the ferry across to the washes, a man in the boat holding the lead cow's rope. [show]
- An oak sprig in a man's hat on the 29th, and a boy with a fistful of nettles for those without one. [show]
- Swifts screaming round the church tower (shipped). [show]

In the game this month [under]: the May fair (day 89), Nan's undoing before the fair, Kit at the fair, Bryony's offer, Wilf's forgetting. Then break days, one every eighth day, to June.

### June (days 120 to 149)

Weather, water and light: mist most mornings, gone early; clear on the 12th. The water falls three inches a week: 37 on the 6th, 28 by the 27th. The shortest nights, and a grey half-light all night round midsummer.

Work: haysel (haymaking) on the high meadows from the middle of the month: mowing with scythes at first light, turning and cocking the hay. Sedge cutting in the fen for thatch ridges and bakers' ovens. Turf cutting finishes; the dried turves are turned. Sheep shearing ends. Eel babbing on warm nights: worms threaded on worsted, the eels' teeth catching in the wool. Thatching. Weeding. The drainage commissioners' surveyor and his men walk the drove with chains and stakes.

Feasts and church days: Midsummer Eve, 23 June: bonfires on the staithe green; St John's wort hung over doors. Midsummer Day, Wednesday 24 June, is a quarter day. Coldhythe's Midsummer horse fair, where Wat buys and sells. Abner and Maud's wedding anniversary, Friday 12 June (shipped: due on the Friday after day 125).

Food: new potatoes; peas and beans; salads; elderflower fritters and elderflower wine set to make; gooseberries; haysel beer carried to the field in stone bottles; eels; cheese; strawberries from cottage gardens.

What ails people: sunburnt necks and arms on the haysel; blistered and cut hands from scythes; sprained wrists and ankles on the hay; stomach complaints from bad water and the heat ("summer complaint", a looseness that kills babies); hay colds; midge and horsefly bites that swell and fester; dry coughs from hay dust; the first ague of the year as the gnats breed in the warm shallows. [under: the village does not know the gnats cause it, and blames fen air.]

Market and carter days: as before.

Details a line could carry:

- Mowers going out up the drove at first light, scythes over their shoulders, and the swish heard from the shop. [show]
- Yellow flag irises along the lodes. [show]
- A Midsummer bonfire on the staithe green, boys jumping it. [show]
- St John's wort over the inn door beside the dried myrtle. [show]
- Hay cocks in rows on the high meadow; a girl asleep against one in the heat of the day. [show]
- Maud on Abner's step in her winter shawl, in June (shipped). [show]
- Bog myrtle hung at the shop door against the midges (shipped). [show]

In the game this month [under]: Wat's second Kit visit, Ivy can't picture her husband (day 120), Bryony at eighteen, Lettice's two cups, Abner's anniversary visit (day 125), Ivy's forgetting.

### July (days 150 to 180)

Weather, water and light: mist and still mornings; clear on the 4th and 19th; dry, no rain spells in the calendar. The water falls three inches a week: 25 on the 4th, 16 by the 25th. Long light at both ends of the day.

Work: haysel on the washes once they're dry, a second, coarser hay; turf carted home by boat and cart and stacked by the back doors; sedge cutting; eel babbing and trapping; children swimming in the lodes (Wilf's sixty-count under water). Thatching. The early corn begins to turn.

Feasts and church days: St Swithin's day, Wednesday 15 July (Sayings); it does not rain this year (the calendar has none). St James's day, Saturday 25 July. Nothing else in the church year until Lammas.

Food: beans, peas, new potatoes, cabbages; currants and raspberries; fried eels on warm nights; cold bacon and bread in the field; elderflower wine drunk; the dairy at its fullest, so butter is cheap and Hob pays in it gladly.

What ails people: ague, the summer's worst, with shaking fits every other day; poppy-head tea brewed in cottages against it and against babies' crying, from white poppies grown in the gardens, and laudanum for those who can buy it from the druggist at Coldhythe [under: the shop has neither; customers mention dosing themselves, and the shop's answer to ague is willow-bark tea and feverfew]; summer complaint; heat and sunstroke; festered bites; cut feet from barefoot children in the lodes; sore eyes from reed dust and glare.

Market and carter days: as before.

Details a line could carry:

- Turf stacks going up beside back doors, new turves brown-black against the old grey. [show]
- Flies stand thick over every horse in Wat's paddock but the mare. [show; the mare is seen to be kept months before calling back is taught on day 150]
- Boys swimming in the lode, their clothes on the bank weighed down with a stone. [show]
- Meadowsweet along the dykes, and the smell of it in the evening. [show]
- A boat loaded to the gunwales with turves being poled up the lode. [show]
- The water in the lode low enough that the eel trap behind Abner's shows its top above the water. [show]
- A man asleep on the inn bench after his dinner with his hat over his face. [show]

In the game this month [under]: Wat teaches calling back (day 150), Moss follows the red heifer into the marsh (Thursday 9 July), Bryony's reed cuts, Abner's grey hair visit (day 176) and Lammas deadline. Hob's mark on the commissioners' list is an open secret at the Bells by this month (`docs/story/village/hob.md`, "Want and secret").

### August (days 181 to 211)

Weather, water and light: clear 3 and 20 August; mist otherwise, dry and still. The water at its lowest: 14 on the 1st, about 6 by the last Saturday, the chalk's low mark for the year. Long light still, shortening.

Work: harvest. Reaping wheat and barley on the clay rise with sickles and scythes, binding sheaves, stooking, carting; a harvest lord leads the reapers and bargains the wage with the farmer. Gleaning after the carting, by women and children. Sedge cutting ends; the reed in the beds is in purple flower. Turf all home. Wildfowling waits. Eels in the traps.

Feasts and church days: Lammas, Saturday 1 August (day 181): the Lammas meadows, closed for hay since spring, are opened to common grazing, and the first loaf from new wheat goes to church. Abner's deadline for Maud's grey hair. On the last Saturdays of August children gather to see the chalk at its lowest and bet buttons on the number.

Food: harvest fare: bread, cheese, bacon, beer carried to the field; apples starting; blackberries at the month's end; rabbits from the last of the standing corn.

What ails people: ague at its height, the worst month for it; harvest injuries: sickle cuts, sprained wrists and backs, thorns in hands from binding thistly sheaves that fester; heat and thirst; stomach complaints from bad water when the wells and lodes run low; harvest dust coughs.

Market and carter days: as before. The carter is busy carrying corn and comes late.

Details a line could carry:

- Stooks standing in rows on the rise above the last house. [show]
- Gleaners coming back with sacks; the smallest child with one ear of wheat (shipped). [show]
- Purple loosestrife along the lodes, and the reed beds turned purple-brown in flower. [show]
- The church door's chalk at its lowest number of the year, and children crowding to read it on Saturday. [show]
- A man in the street shaking with ague in the August sun, a coat over his shoulders. [show]
- Cracked mud on the low end of the drove, where it floods in winter (shipped flood line). [show]

In the game this month [under]: Abner's offer, Hob following Abner (only where Abner doesn't trust you), the summer arc running on into early September.

### September (days 212 to 241)

Weather, water and light: rain 4 to 8 and 18 to 22; clear on the 12th; mist otherwise. The water turns and rises an inch a week: 7 on the 5th, 10 by the 26th. Day and night about even by the month's end. The full moon on the 26th is the harvest moon.

Work: the last of the harvest carting; the harvest home; gleaning; ploughing begins; the first silver eels run downriver on dark nights, the new moon on the 11th; fowlers bring the punts out. Fruit picking. Turf is all stacked. Threshing begins.

Feasts and church days: the harvest supper (East Anglians call it the horkey), held by a farmer for his reapers in his barn early in the month, with plum cake, beer, songs and a "largess" cry when the reapers go round asking for money. Holy Rood day, 14 September: nobody goes nutting (Sayings). Michaelmas, Tuesday 29 September (day 240): quarter day, rents, Michaelmas goose, hiring of servants at Coldhythe's Michaelmas fair; the end of blackberrying (Sayings). The Michaelmas vestry, where Amos reads out the drainage commissioners' list of occupiers, with Hob's mark on it. Kit's ring falls due at Michaelmas.

Food: goose at Michaelmas; apples and pears; blackberries and elderberries; nuts; the new wheat bread; eels in plenty from the first runs, stewed and jellied and salted down; the first wildfowl.

What ails people: ague still; sickle and stubble cuts on hands and shins that fester; coughs return with the first cold mists; stomach upsets from windfall fruit; rheumatism back with the rain; strained backs from threshing.

Market and carter days: as before. Michaelmas is a carter Tuesday.

Details a line could carry:

- The swallows leaving the shop eaves one morning, all at once (shipped). [show]
- Plum cake and beer carried into a barn up the street for the horkey, and singing late. [show]
- Eel men going down to the traps at the sluice on a moonless night (shipped harvest line). [show]
- A goose walked up the street on a string on Michaelmas morning, to the pot. [show]
- Wasps at the windfall pears under the tree over the road (shipped). [show]
- Hazelnut shells spat in the road by children (shipped). [show]
- Amos's pear set down by the scales (shipped: every autumn). [show]

In the game this month [under]: Amos's pear, Ebba's saying and his ask (day 215, Friday 4 September), which ends the summer arc.

### October (days 242 to 272)

Weather, water and light: rain 2 to 6, 14 to 18 and 27 to 31; clear on the 9th and the 23rd, the last clear mornings until March; fog from the 24th on, every day to the year's end. The water rises two inches a week: 12 on the 3rd, 20 by the 31st. By the month's end the light goes before the afternoon is over.

Work: the silver eel run at its height on dark, stormy nights (new moon on the 10th), every trap and the sluice nets full, and the catch salted down with salt bought at the shop; wildfowling begins in earnest, punt guns on the mere and ducks led up the pipes of a decoy on the far side of it; wheat sowing on the rise; threshing; apple picking; the pigs fattened on gleanings and acorns; starlings come to roost in the reed beds at dusk.

Feasts and church days: Old Michaelmas, 10 October: the last day anyone will eat a blackberry. The twelfth of October, Monday (day 253): Maud's day, the day she was called back, which this year comes round on the calendar like any other day; Abner says nothing about it. St Luke's little summer, a mild spell around the 18th. All Hallows' Eve, Saturday 31 October: in East Anglia then, not much of a night [under: little Hallowe'en custom is recorded for the fens in this period; don't invent a big one].

Food: eels in every house, fried by night (shipped); salted and smoked eel for the winter; apples, pears, quinces; wildfowl; the first pork from early killing; nuts; sloes into gin for those with gin.

What ails people: chesty and feverish coughs as the fog comes back; rheumatism and stiffness with the rain; chapped hands from wet nets and eel traps; festered fish-spine and hook cuts; the ague's autumn fits; colds.

Market and carter days: as before.

Details a line could carry:

- Starlings coming in over the reed beds at dusk in a great turning cloud and dropping all at once into the reed. [show]
- The guns on the mere before light (shipped Ivy news line). [show]
- Eels hung in rows in a chimney to smoke; the smell of it in the street. [show]
- A woman with a basket of sloes, pulling a face at each one (shipped). [show]
- Whooper swans on the flooding washes, calling. [show]
- Fieldfares in the churchyard yews, stripping the berries. [show]

In the game this month [under]: Kit's cough "since Michaelmas" and Wat's two ways (day 246, Monday 5 October), Josiah's shawl (day 261), and on the same day Amos's own visit that tells you the street knew (`docs/story/village/shopkeeper.md`, "Day 261: the street knew"); Bryony at the fen edge, Hob's forgetting.

### November (days 273 to 302)

Weather, water and light: fog every day; rain 4 to 8; snow 24 to 27. The water rises three inches a week: 23 on the 7th, 32 by the 28th, and the washes begin to flood again. Dark at both ends of the shop's day.

Work: cattle brought off the washes before the floods; reed cutting starts after the first frosts and leaf-fall; pig killing, and the shop sells more salt in this month than in any other, for the salting tubs; threshing; wildfowling; the last of the eel run on the dark nights (new moon on the 9th); hedging and ditching.

Feasts and church days: All Saints, Sunday 1 November; All Souls, Monday 2 November. Bonfire night, Thursday 5 November: a guy carried round by boys asking a penny for him, burnt on the staithe green with squibs. Martinmas, Wednesday 11 November: the last day any patron's work can be done; pig killing ("Martinmas beef" and pork), the year's grazing ends; a mild spell around it is St Martin's little summer. A year since Richard Pask died. The ending is decided the day after (day 284), and the Martinmas lines ride that entry, keyed on beat ids. St Andrew's day, 30 November.

Food: fresh pork after the killing: chitterlings, brawn, pork cheese, sausages, lard; pig's fry carried round on plates to the neighbours (custom: the plate goes back unwashed, or the luck goes with it); salted pork for the winter; wildfowl; eel; apples from store.

What ails people: chesty and feverish coughs, the start of the long coughing season; rheumatism; chilblains at the month's end with the snow; cuts and burns from pig killing and scalding; stomach upsets from fresh pork eaten too rich.

Market and carter days: as before. Bonfire night falls on a Cobb Thursday.

Details a line could carry:

- A pig killed up the street, then the street quiet (shipped). [show]
- A boy with a guy in a barrow, cap held out. [show]
- A plate of pig's fry on the shop step under a cloth, from a neighbour. The plate goes back unwashed. [show]
- Cattle driven up the drove off the washes, the drovers' dogs working them through the mud. [show]
- Snow on the reed beds at the month's end, the causeway posts each with a white cap. [show]

In the game this month [under]: Abner's last visit by Martinmas; the ending day; the late-autumn endings' scenes.

### December (days 303 to 333)

[under] After Martinmas only the endings' scenes play. Keep what an ending uses: Christmas Day, the Honest prices afternoon. The [show] marks below apply to that afternoon only.

Weather, water and light: fog every day. The water rises four inches a week, the fastest of the year: 36 on the 5th, 48 by the 26th. The washes are a sheet of water; with hard frost they freeze and the skating starts. The shortest days: lamps lit for the morning and again for the afternoon.

Work: reed cutting; threshing; wildfowling; pig killing; hedging; the year's eels salted and smoked; skating when it freezes; women spinning and mending by the fire.

Feasts and church days: St Thomas's day, Monday 21 December: widows and old women go "Thomasing" from door to door for a gift of flour, wheat or a penny toward their Christmas. Christmas Day, Friday 25 December (day 327): greenery (holly, ivy) in the houses from Christmas Eve, the big log on the fire, church in the morning, carol singers in the street at night. Boxing Day: Christmas boxes for those who served. The Honest prices ending's afternoon falls on Christmas Day.

Food: frumenty (wheat boiled in milk with spice) on Christmas Eve; plum pudding or plum cake; roast goose, wildfowl or pork; mince pies; ale; Christmas cheese.

What ails people: chesty coughs, feverish colds; chilblains; chapped hands; rheumatism; sprains and broken wrists on the ice; stomach complaints from Christmas food; old people's chests failing.

Market and carter days: as before. Christmas Day is a Friday, and the engine sends the cart; write nothing that has Josiah stay away.

Details a line could carry:

- Old women going door to door on St Thomas's day with a bag for flour. [show]
- Holly over the inn door alongside the myrtle. [show]
- Carol singers with a lantern stopping at the shop window. [show]
- The first skaters out at the Thew pit, a flooded old turf-digging behind Abner's that freezes first. [show]
- A string of teal held up to the window by a fowler (shipped). [show]
- Frost ferns on the inside of the window (shipped). [show]

In the game this month [under]: only endings' scenes.

### January (days 334 to 364)

[under], the whole month: nothing plays between the endings' Christmas and the Broker's Candlemas.

Weather, water and light: fog every day. The water rises two inches a week, from about 50 toward 58 across the month, and the washes are flooded and, in a hard frost, frozen for miles. Short days, lengthening at the month's end.

Work: reed cutting; skating matches on the frozen washes; fowling; threshing; mending nets, eel traps and punts; osier cutting.

Feasts and church days: New Year's Day; Twelfth Night, Wednesday 6 January, the end of Christmas. Plough Monday, 11 January (day 344), the first Monday after Twelfth Night: the ploughboys, faces blacked, one of them dressed as a woman (Bessy), drag a plough round the village and dance for money and beer; a house that won't pay may find its doorstep ploughed up. Fen villages called these dancers molly dancers. The Bells gives them their dinner. St Agnes' Eve, 20 January: girls go to bed fasting to dream of who they'll marry [under: if Nan is alive, it is a day she minds, and nobody knows why]. St Paul's day, 25 January (Sayings).

Food: salt pork, bacon, the clamp's potatoes and swedes, dumplings, eel from glaives, wildfowl; Plough Monday's beer and cake at every door.

What ails people: as December, plus frostbitten ears and fingers on the skaters and fowlers, and broken bones on the ice.

Market and carter days: as before.

Details a line could carry:

- A skating match on the washes for a leg of mutton, men racing in pairs on iron skates with wooden soles strapped to their boots. [under]
- The ploughboys at the door with blacked faces and a plough on a rope, one in a dress. [under]
- The mere frozen, and men walking across it to the far side for a bet. [under]
- A man sawing a hole in the ice to water his cows. [under]
- Three lads with skates hung round their necks (shipped). [under]

In the game [under]: Candlemas comes round again on day 366 (Tuesday), the Broker ending's evening.

### February to early April (year two: days 365 to about 430)

Same work, food and weather as year one. The dates move: Candlemas Tuesday 2 February (day 366); Shrove Tuesday 9 February; Ash Wednesday 10 February; Mothering Sunday 7 March; the ninth of March, Tuesday (day 401), the anniversary, the Everyone-else-is-all-right morning; the nine nights 16 to 24 March, with Palm Sunday on the 21st inside them; Lady Day, Thursday 25 March (day 417), a Cobb day and also Maundy Thursday, three days before Easter Sunday on the 28th; Good Friday the next day; the Spread thin week runs to early April. Unlike year one, there is no clear morning on 8 February (the calendar marks it fog).

## Sayings

Each is something a villager would say in passing, and none needs explaining on screen. Most are weather and feast lore, as in any English village; the marsh ones should stand out among them.

Weather, work and feasts [show]:

- "Half your turf and half your hay left on Candlemas Day." The farmers' saying has corn for turf; a fen house counts its turf stack (Mardle's version is proposed).
- "Marry in Lent, live to repent." Said of Bryony's Lady Day wedding, by the old.
- "Gotobed women don't marry. They keep shop. Ebba's mother never did, nor Ebba, and neither have you." Nan's, said to the shopkeeper's face once. Hester and Mary stay [under]; this line is all of them that reaches the screen.
- "St Swithin's day, if thou dost rain, for forty days it will remain." 15 July; this year it doesn't rain.
- "The Devil goes nutting on Holy Rood day." 14 September, so nobody goes nutting.
- "After Michaelmas the Devil spits on the blackberries." Nobody picks after Michaelmas, and the strict stop at Old Michaelmas, 10 October.
- "If St Paul's day be fair and clear, it doth betide a happy year." 25 January [under: after the game's year].
- "She's moving." Said on Saturdays of the water mark, up or down: good news, and the ordinary greeting at the church door. Nobody has a phrase for the other thing.
- "Let it go off." Of meat or milk past its time, and of grief: it should change, the way milk should sour.

The marsh, and luck [show unless marked]:

- "If you stop waiting for someone, the marsh sends them home." (shipped, said at the Bells)
- "A debt doesn't wait on a burying." (Nan, shipped)
- "Sweet as Sunday." Of milk that hasn't turned: it used to be praise, and now it comes with a sideways look.
- "Is it turning?" A greeting between women in the morning, meaning the milk, and meaning "all well with you?" The answer they want is "turning nicely."
- "Gone out." For someone who walked into the marsh. It is rare and it carries a charge, because only the tied can be taken: "Gone out? Then somebody asked." Ordinary drowned men are "drowned", and buried. [show, sparingly]
- "Count the posts." What you tell anyone who has to go out on the causeway on a clear day. [show, from week 2]
- "That's the Neighbour's." Of the last eel in a trap, the last bunch of reed left standing, the fallen apple you leave. Said at home and to children.
- "Saltcote asked." Said by parents born after the sickness, to their children, as the whole argument against; never where a Saltcote family can hear, and it stops when Nan comes into the Bells. The old never say it. [show, rarely]
- "Must have asked." First of all the everyday tease for small luck ("Hens laying in February? Must have asked"), and heard that way at least twice before it is used of a real sign. Then it is how rumour goes: "Her knees stopped aching at Christmas. Must have asked." Everybody knows where the line between the two is, and the tease bites because of it (planting order under "Weeks 2 to 4", below).
- "She'll come up the causeway in her own time." Said kindly to a gone-out family, and not believed. [under]

## Premise lines

### Days 1 to 5

Days 1 to 5 are Candlemas Monday 2 February to Friday 6 February, all fog. Played: days 1, 2 and 4. Days 1 and 2 have one counter slot each and day 4 has three (`days.json`). Josiah only comes on Tuesdays and Fridays, so his line rides on his day-2 cart scene; day 4 is a Thursday. Each lore line is the tail of a visit whose first beat is the speaker's own business, and one day-4 slot goes to Hob with no marsh line at all. Wilf's and Bryony's shipped rumours (Gran's knees, the fog lifting) are not lore and stay. These are the whole of the premise before the walk on day 7: four spoken lore lines and one idle image. No line uses "asked" before Nan's ear or Josiah's line. Hold every other lore idle (the shipped `idle_knock` included) out of days 1 to 5. Each line has had its `writing-craft` pass.

| Day | Channel | First beat: their own business | Lore tail |
| --- | --- | --- | --- |
| 1, Mon 2 Feb, Candlemas | Morning counter slot | Any pool visit. | None. |
| 1 | Night, `wilf_eels` at the step | The pail of eels on the step, cold and alive (shipped `wilf_eels_on_step`, `wilf_eels_cold`). | Wilf: "I left the little one in the trap. Mum says the last one's the Neighbour's." Susan, from the lane, not seen: "Wilf." He goes red to the ears and runs. |
| 2, Tue 3 Feb | Morning counter slot: Nan | Nan: "My linctus. And don't count it out drop by drop." | Nan: "I clipped a girl's ear at your yard gate this morning. She stood there facing the fen, saying she wished the fog would lift. You don't wish that. Not for the weather, not for anything." |
| 2 | Morning, `josiah_cart` | Salt; Coldhythe wants anything bottled; Mother Sedge's door (shipped `josiah_wants_bottles`, `josiah_sedge_door`). | Josiah: "Asking, Coldhythe calls it. You'd go to the old woman up at Coldhythe and say it to her face, whatever it was you wanted. I've carried plenty to her door. What they said on the step was never my business." |
| 2 | Idle vignette | | Shop: "A woman goes all the way down the lane to fetch her boy rather than shout his name across the fen. She brings him back by the collar." |
| 4, Thu 5 Feb | Counter: Amos | Candles for the vestry, and the clock (shipped `amos_greets`, amended to clock-winding). | Amos: "I write down the ones who go out into the marsh, at the back of my own book. Nobody has asked me what it's for." |
| 4 | Counter: Hob | Shipped `hob_greets` (the cows in a mood), then: "That red heifer I bought at Coldhythe market. She's knocked two fence hurdles down since Tuesday, and this morning she stood in the water trough, drinking out of it. I paid too much for her." | None. |
| 4 | Counter: third slot | Any pool visit. If it draws Ivy, she opens with eggs, not grief. | None. |

The order of day 2's two scenes doesn't matter: neither lore line needs the other first.

### Weeks 2 to 4

The rest of the premise comes after the walk, at most one lore line a visit, each closing an ordinary visit. On most routes the played days in these weeks are 10, 15, 22 and 25; the rest of the days get played when work is open. So these lines are fixed by their order, not their dates, and anything not reached by day 28 moves into days 30 and 31.

- Hob's tease, week 2, a winter visit, no lore. [show] Hob: "The ice on the washes will bear a man now. You won't be wanting my rake this year."
- Nan's bun. Day 10, her visit (shipped `nan_in_for_linctus`), before her winter visits end. [show] Nan: "I've brought you a bun. Count the raisins, you always do. There's eleven."
- Two knocks. The shipped `idle_knock`, once, in week 2. Its reason stays unsaid. [show]
- Sour milk. Hob, customer news line, on day 10, the played day before day 15's sweet churn. [show] Hob: "The churn's gone sour overnight, right through. That's a dairy doing what it should."
- Count the posts. Nan, customer news line, on a played day before her winter visits end on 14 February other than day 10; if none is played, Bryony carries it as Gran's word ("Gran says next time the fog lifts, you're to count the posts."). It comes before the clear morning of 9 March. [show] Nan: "You were out on that causeway Sunday. Next time count the posts and look at nothing else."
- Must have asked, first plant: trivial luck, laughed at. Bryony, gossip, week 2 or 3. [show] Bryony: "Wilf pulled a pike out from under the ice as long as his arm. Lettice told him he must have asked the marsh for it, and he's been carrying it round the whole street."
- Must have asked, second plant: Ivy's hen, late February (week 4), when the brown hen lays her first egg since Martinmas. She says nothing after it, and the tease falls flat on her. This is the first time it shows an edge. It is not a confession: Ivy never confesses. [show] Ivy: "The brown hen's laid, her first egg since Martinmas, when the pigs were killed. Lettice said the hen must have asked the marsh for it, and they all laughed at the Bells."
- The chalk. Amos, customer news line, weeks 3 or 4, only in a week the mark moved. [show] Amos: "Up an inch on Saturday, and five of us at the door to see it. The week it stops moving, you'll see nobody standing there at all."
- The staithe throw. Idle vignette, weeks 2 to 4. [show] Shop: "Down at the landing a man throws a clay pipe off the end of the boards and stands looking at the water where it went in. Nobody calls out to him."
- The shutter. Idle vignette, an evening slot, never straight after a heavy scene. [show] Shop: "Down the lane, someone closes the fen-side shutter before they light the lamp."
- Must have asked, as rumour of a real sign: Hob, customer news line, after Wat's first visit (day 10) and after both plants. [show] Hob: "When Wat Fenner's mare walked home out of the water, they said at the Bells he must have asked the marsh for her. They still say it when he's not in. Not that I'm saying."
- Ivy makes no confession. If she touches it at all, it is late (after her forgetting in June), and only this: [show] Ivy: "Folk say I asked the marsh. I'll say nothing to that."
