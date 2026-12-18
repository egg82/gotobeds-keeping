# Village bible: Mr Pellam Cobb

Part of the village bible; the index is `docs/story.md`.

## Mr Pellam Cobb, inspector of remedies

### Life

- About fifty. Lives in Coldhythe's low town, on fen ground, with Mrs Cobb and her linnet. Drives to Mardle every Thursday morning in a trap drawn by a grey cob. Dines at the Bells on Thursdays (shipped). **[under]**
- The county posted him to Mardle the spring after Ebba went. The old inspector had read the stuck door that winter and said nothing. Ebba never met him; she left no note on him in the book. **[under]**
- Owns brass scales, a satchel of forms, a notebook he uses for the church door (shipped). Paid by the county.
- Penalties: his coin fines fall on Coldhythe shops. The shop in Mardle takes no coin, and its penalty is the seal. The law was once a hanging matter, after Saltcote; nobody alive in Mardle talks about that. **[under]**

### Voice

- Formal, exact, legal: "as the law requires", "I shan't keep you a minute longer than the law requires" (shipped). Polite before every penalty. Never touches anyone (bible). Never says please until the shipped back-door scene. **[show]**
- Never says "the Neighbour". He says "the water is being held" (shipped).
- Sample lines:
  - "Good day. The law asks me to weigh the sundew. It does not ask me to admire it, though I do."
  - "No, thank you. I may not accept anything from a shop I inspect. Not even tea."
  - "The church door says the water is moving, and I am bound by what it says."

### Body

- Gout, his alone: a hot, swollen great toe after the Bells' Thursday dinners in winter and after Michaelmas goose. He walks stiffly to the scales and buys nothing for it here. One counter line at most: "The law forbids me your colchicum, the gout medicine. I buy it in Coldhythe, at twice the price, from a man I would not let weigh flour." **[show]**

### Want and secret

- Want: a clean report, and the April number unchanged. **[show]**
- Secret: the someone at home he would like kept (shipped `cobb_someone_at_home`) is Mrs Cobb, ill with something slow. She lives on fen ground, so a keeping would hold. He asks only once Mother Sedge is gone and your back room is the only one left. **[under]** Her bottle in July is the lawful thing he does first.

### Bottle for the step

Day 176, the afternoon. It combines what came before. Proposed: the lines below are #618's (head `0ac6176f`), not yet shipped. The rules every folk form keeps: `docs/story/village/living-with-the-marsh.md`, "Everyday folk forms at the counter". **[show]**

- **Why:** a bottle for Mrs Cobb's doorstep in the low town, against the damp coming in, and the fever air that comes with it. He pays in full, in kind, and writes it in the ledger himself.
- **The lines:**
  - `cobb_bottle_not_county`: "Before anything else, this is a private matter, not the county's. I should like that understood."
  - `cobb_bottle_wife`: "Mrs Cobb would like a bottle for her doorstep in the low town, against the damp coming in, and the fever air that comes in with it. I carried her water down myself, in that little bottle. I would not trust it to the carter."
  - `cobb_bottle_pins`: "She has sent a thread from her shawl, and a pin from her sewing box. The law has nothing to say about pins. I looked."
  - `cobb_charm_made`: "Thank you. Mrs Cobb will put it under her step tonight. If the damp and the fever stay out, the law does not oblige me to know why."
- **What goes in:** her water; the thread from her shawl, which narrows the call to the damp and the fever air at her door, and her linnet; the pin from her sewing box, bent, which turns the linnet back; honey. Salt is a decoy.
- This plants Mrs Cobb months before the back door. A player who made this bottle knows whose door it was when he comes round by the yard.

### Ties

- Lettice feeds him and passes on what he says (shipped). On Thursdays the must-have-asked talk at the Bells stops while he eats. Wat names him the same price as anyone (shipped). Amos: polite and wary.
- The rarities: a rarity a patron pays enters stock and is booked under that day's counter sale. When stock outruns what the counter could have sold, his weighing has teeth. **[under]**
- The shopkeeper: he declines the cup every Thursday, and is offered it every Thursday. **[show]**

### His year

1. Every Thursday morning. The stage set by the chalk (bible).
2. Day 81 (Thu 23 Apr), St George's day: the Saltcote count, by trap on the Saltcote road, back the same evening. **[show]**
3. Day 176 (Mon 27 Jul): Mrs Cobb's bottle. **[show]**
4. Michaelmas: the commissioners' business is not his, and he says so. **[show]**
5. Late game, shipped and conditional: the back door.

### News he'd carry

His Thursday call is a placed scene (cast cobb, gated on `cobb_introduced` seen) on the four played Thursdays after his introduction, days 25, 46, 81 and 284 (afternoon on 25, 46 and 81; the morning, after the rest, on 284): the cup offered and declined, then one news line. Only the lines named below ship; the rest stay here unshipped, since no played Thursday falls in winter after his introduction, none in harvest before day 284, and a visit's news (`counter/news.py`) belongs to diagnosis visits only, which he is not.


**Winter**
1. *ordinary.* **Unshipped: no played winter Thursday after the introduction.** "Mrs Cobb keeps a linnet. It sings all winter, which is more than anyone else in the house does." **[show]**
2. *ordinary.* **Unshipped, as is the gout line in Body.** The gout line (Body). **[show]**

**Thaw**
3. *thread.* **Ships on day 25.** "On St George's day I drive out to Saltcote with the form. The road gets no better." Sets up the count. **[show]**
4. *thread.* **Ships on day 46.** "There is a column on my Saltcote form headed Changes. Three Aprils running I have drawn it up fresh and left it empty." Plants the column. **[show]**

**Green**
5. *thread.* **Ships on day 284** (the count is taken on day 81, after his call; season harvest, and Gran not kept). After a forty: "This April, at Saltcote, I wrote in the Changes column. I find there is no form for what comes next." Pays off the count. The count lines never mention Kit. **[show]**
6. *thread.* **Ships on day 81**, on every route. "The commissioners mean to measure this fen again, I'm told. That is not my department." **[show]**
7. *marsh.* **Unshipped: the hold is unsteerable, so `branch_reachable` cannot place a scene gated on its stuck bands (`sim/branches/check.py`, `_aims`).** On any still week (the mark stuck, not moving), with no month in it: "The commissioners have read your church door too. They say a fen whose water won't fall needs a drain, not a parish meeting." **[show]**

**Harvest**
8. *feast.* **Unshipped: it waits for the feast lines' own issue.** "Mrs Crane gave us goose on Thursday, for Michaelmas. I am paying for it with the gout in my toe." **[show]**
9. *ordinary.* **Ships on day 284 when Gran was kept.** "A shop in Coldhythe was fined last week for selling short measures of laudanum. The law at work. The man had it coming for years." **[show]**
