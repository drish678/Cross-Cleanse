# Usability Test Findings — Round 1

**Date:** December 2026
**Participants:** 3 (moderated, think-aloud, using `04-usability-test-script.md`)
**Names removed.** Participants are labeled P1–P3.

| ID | Age / gender | Skincare experience |
|----|--------------|---------------------|
| P1 | 21, F | Some (targets dryness and dullness) |
| P2 | 53, F | Beginner ("I absolutely know nothing about it") |
| P3 | 22, M | Experienced (targets anti-aging), doesn't track ingredients |

> Small sample (n = 3). These findings show where people struggle; they are not statistics. Plan a second round of 2–3 tests after the fixes.

## Tasks

| Task | P1 | P2 | P3 | Result |
|------|----|----|----|--------|
| **T1** Take the quiz | ✅ 1:09 | ✅ 1:29 | ✅ 1:31 | 3/3 completed, avg ≈ 1:23 |
| **T2** Explain why each product was picked | ⚠️ 0:30, difficulty | ✅ 1:09 | ✅ 0:34 | 3/3 could name the concern; none could explain the ingredients |
| **T3** Check if the routine is safe with retinol | ⚠️ 1:01, difficulty | ❌ 0:31, not completed | ⚠️ 0:50, difficulty | **0/3 completed easily** |
| **T4** Find a cleanser under $15 for oily skin | ✅ 0:28 | ✅ 0:21, easy | ✅ 0:10 | 3/3 completed, fast |
| **T5** Buy one of the products | ✅ 0:31, easy | ⚠️ 0:29, difficulty | ✅ 0:29 | 3/3 completed; 2/3 unhappy with where the link goes |

## Wrap-up questions

**Confidence the routine suits their skin (1–5):** 3, 3, 4 → **average 3.3**

| | Most confusing | What they wish the site told them |
|---|---|---|
| P1 | Can't see which product they're buying after clicking Shop | Customer reviews and ratings; how likely each product is to help their skin |
| P2 | Shop goes to Google, not a place to buy | A plan, and a follow-up on how their skin is doing after 21–30 days; save the plan |
| P3 | Results page is overwhelming; wants 3–4 products max, too much scrolling | More detailed reasoning: "All the products were placed based on one question" |

## Findings

### 1. The conflict check is hard to find and hard to understand (T3, 0/3 easy) — High
- P2 didn't know what retinol is: "I have no idea what is a retinol, I am a beginner."
- P3 couldn't find where to check: "I don't know where I can find this."
- P1 saw ingredients but not the clash: "It gives me the ingredients but I don't know which one clashes."
- **Implication:** the current-actives question in the quiz isn't enough. Users need a visible conflict checker, plain-language names ("retinol, a vitamin A anti-aging ingredient"), and a clear statement of which two products clash.
- **Supports:** R6 (standalone conflict checker), R3 (specific explanations).

### 2. "Why" explanations are too generic (T2, wrap-up) — High
- Users could repeat the concern tag ("picked for anti-aging", "targeting dryness") but not what the ingredients do. P1: "I don't know what any of these ingredients do."
- P2 noticed her second concern (dark circles) wasn't addressed.
- P3 felt picks came from one question.
- **Supports:** R3 (specific explanations), R4 ("How we picked these"). This matches the survey: "explains why" was the top trust factor (5 of 18).

### 3. Shop links break trust (T5, 2/3) — High
- Links go to a search page (Google or Soko Glam search), not the product. P1: "I can't see which product I'm buying." P1 and P2 both suggested linking straight to Amazon.
- P2 wanted images to compare and make sure it's the right product.
- **New requirement:** direct product links and product images.

### 4. The routine is too long for beginners (T2, wrap-up) — Medium
- P2: a 6-step routine is "a lot, I need a curated plan."
- P3: recommend "3–4 products max", and don't make me scroll.
- **Supports:** R9 (experience level). Proposed: a 3-step starter routine by default, with the full routine on demand.

### 5. Trust needs evidence (wrap-up) — Medium
- Confidence averaged 3.3/5. P3: "How would I know this is reliable?" P1 wants reviews and ratings.
- **Supports:** R7 (reviews from similar skin), R4.

### 6. Follow-up and saved plans (wrap-up) — Low (future)
- P2 wants a saved plan and a check-in after 3–4 weeks.
- **Supports:** R11 (saved routines). New idea: check-in reminder.

### 7. Bugs
- Can't unselect "No restrictions" to pick "Fragrance-free" (P1).
- Products added after building the routine don't show up (P1).
- Skincare budget allows only one choice (P2). This is intended, but the question wording should make that clear.

## Next changes (M3), in priority order
1. Fix the two bugs.
2. Direct product links and product images.
3. Plain-language "why": what each key ingredient does, and which of the user's concerns it covers (all concerns, not just one).
4. Clearer conflict check: name both products, explain the ingredient in plain words, and add a standalone checker.
5. Starter mode: 3-step routine by default, "Show full routine" to expand.
6. Later: reviews and ratings, saved plans, 3-week check-in.

## Metrics to re-test after M3
- T3 easy completion: 0/3 → target 2/3 or better
- T2: user can explain at least one ingredient's purpose
- Confidence: 3.3 → target 4+
