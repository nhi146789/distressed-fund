# Design note: the thesis breaks while you hold (roadmap item a)

Approved by Vinh, 8 December 2026, with the suggested answer to every question in §7. Nothing here is built yet; the build starts with the Cases & market chat (§6).

## 1. What changes for the player

Today a case is one decision: work, call, `COMMIT`, wait for resolution. After this, a held position meets **two or three events** between `COMMIT` and resolution. Each one asks the question a real holder faces: *is my thesis broken, or is the market panicking?* The answer is one of **hold, add, cut, flip**. The debrief marks every answer, not just the original call.

## 2. The events

Each case's path carries a short dated list of events, written for the six authored cases and drawn from a template set for the 48 generated ones.

| Kind | Example | Usually |
|---|---|---|
| Filing | A 10-Q with EBITDA down 15%, leverage at 6.8x against a 7.0x covenant | Real information |
| Liquidity | A revolver draw, a missed coupon with a 30-day grace period | Real information |
| Process | Restructuring advisers hired, a creditor group forming, a standstill | Ambiguous: it depends where you sit in the stack |
| Market | A forced seller dumps a block; a sector shock | Often noise that reverses |
| Bid | Another fund offers a price for your paper, with a published step-down | An `Offer` (below) |

Every event is either **signal** (it really moves what the claim is worth) or **noise** (the price moves and comes back). The same flag the tape already carries. It is hidden until resolution, like the single-source flag.

## 3. Price between COMMIT and resolution

Today a held tranche is the anchor times the macro factor, so nothing happens to it on its own. The build adds an **idiosyncratic path per case**. It starts at the anchor, jumps on each event (signal events stay moved, noise events revert over a few weeks), and converges on the resolution value only near the end. It is seeded from the company's own stream, so it is reproducible.

The risk to manage is that "follow the price" becomes the winning strategy. Two guards: noise events must sometimes move the price *further* than signal events do, and convergence starts only in the last fifth of the path. A test checks that a player who always follows the price does no better than holding, across all 54 names.

## 4. The decision

- **It arrives as an inbox item**, on the existing two-clock design (`career/decisions.py`). The world moves on the calendar, the decision waits on desk days, and nothing is decided while you are away. Ignoring it while working on other names lapses it to **hold**, never to a sale.
- **Re-underwriting costs time.** Reading the event properly (the new 10-Q, the covenant test) costs a half-day, like any other piece of work. You may answer without it; the debrief says so. This ties the feature into the triage that is already the game.
- **Choices.** Hold. Add a clip at the mark. Cut part or all at the bid. Flip: close and short the same tranche (see §7). Every trade goes through `Book` at the mark, as now.
- **A bid for your paper** is an `Offer` with a printed step-down ladder, exactly like the Halcyon consent: its terms decay on the calendar, it never vanishes while you are away.

## 5. Marking, twice, as the calls already are

- **Coherence, when you answer:** does the choice follow from your own five calls? If the event pushes EBITDA below your stated downside, your thesis is broken by your own numbers: cutting is coherent and holding needs a reason. If the event is inside your range, adding at a lower price is coherent. This uses only your calls and public inputs, so it carries no answer.
- **Correctness, at resolution:** each choice against the counterfactual of holding, in P&L and in HPR or IRR, and against the benchmark over the same dates. The debrief draws every decision on the NEWS chart and reveals which events were signal and which were noise.

Neither mark touches a statistic. Standing, Street and Credibility never change a price, an event or an outcome; at most Street could bring a bid earlier (an access effect).

## 6. Who builds what

| Part | Chat |
|---|---|
| Event lists per case, event templates for generated names, the price path, the "follow the price does not win" test | Cases & market |
| The inbox decision, the half-day re-underwrite, hold/add/cut/flip, both marks | Career & floor |
| The event card, decisions drawn on the NEWS chart, the debrief section | Office & screens |
| Any change to how a bid or a missed coupon reaches the waterfall | Waterfall & LME rules (probably none) |

Rough size: 2–4 usage windows, in the order above.

## 7. Decisions (Vinh accepted each suggestion, 8 Dec 2026)

1. **Flip.** Allow long-to-short on the same tranche? It is realistic and teaches the most, but it doubles the cases to mark. *Suggested: yes, but only after a half-day re-underwrite.*
2. **How many events.** Two or three per case, or more on the authored six? *Suggested: two or three for all, three on the authored six.*
3. **Lapse.** An ignored decision becomes hold. Should ignoring cost Credibility (the MD notices)? *Suggested: a small Standing cost, never a price effect.*
4. **Unheld names.** Events land on the tape for every name, held or not, as ordinary news. Agree? *Suggested: yes; it makes the tape richer and costs nothing extra.*
5. **Clip size for add and cut.** Fixed clips (a quarter of the position) or any size? *Suggested: quarters, so the marking stays readable.*
