# Cross Cleanse: Product Requirements Document

| | |
|---|---|
| **Version** | v1.1 (updated after usability test round 1; M3 built) |
| **Owner** | Drishya Sanghavi |
| **Last updated** | December 2026 |
| **Status** | Based on market research and exploratory user research ([findings](../research/03-user-research-findings.md): 6 written interviews, 18 survey responses) |

> **How to read this:** **✅ Evidence** = backed by market research, user research or the current code. **🟡 Early signal** = supported by user research, but the sample is small. **🔬 To validate** = still an assumption. User research samples are small, so counts are shown instead of percentages.

---

## 1. Summary
Most people don't know their skin type or which ingredients suit them, so they buy by trial and error and sometimes combine products that irritate their skin. Cross Cleanse turns a short quiz into a personalized morning and evening routine, checks it for ingredient conflicts, and explains each pick. This PRD defines the next version: one that works out skin type instead of asking for it, checks the products people already use, and measures whether it actually helps.

## 2. Problem ✅ Evidence
| Finding | Figure | Source |
|---|---|---|
| Don't know their skin type | 70% | CeraVe survey, 2,000 U.S. adults 18–40 |
| Don't know which ingredients to look for in a cleanser | 80% | CeraVe survey |
| Frustrated finding products that work for them | 90% | Drive Research, 1,000+ women |
| Have found the "perfect" routine | under 20% | Medovie poll, 2,000 UK adults |
| Unsure which products can be used together | 59% | Professional Beauty |
| Already use AI for skincare or bodycare advice | 32% | Haut.AI, 1,238 U.S. women |

Full sources and caveats: [Market research](../research/01-market-research.md).

**Problem statement:** People can't choose skincare confidently because they don't know their skin type, don't understand ingredients, and can't tell which products clash. The result is wasted money, irritated skin, and routines people abandon.

## 3. Goals and non-goals
**Goals**
1. Give people a routine they feel confident using, without needing to already know their skin type.
2. Prevent harmful ingredient combinations, including with products people already own.
3. Make every recommendation understandable: what it does and why it was chosen for this person.
4. Measure whether the product works, so future decisions are based on data.

**Non-goals (this version)**
- Diagnosing or treating skin conditions. Cross Cleanse gives cosmetic guidance, not medical advice.
- Photo-based skin analysis or face scanning.
- Custom-formulated products.
- Selling products. Cross Cleanse links to independent retailers instead.

## 4. Target users 🟡 Early signal
User research found two distinct groups ([findings](../research/03-user-research-findings.md)).

| | **The casual beginner** (primary) | **The skincare enthusiast** (secondary) |
|---|---|---|
| Who | Early 20s, simple routine (cleanser, moisturizer), buys from TikTok or family recommendations | Mid-20s to 30s, uses actives, follows skincare online |
| Knows which ingredients clash | No: 0 of 6 check ingredients; they rely on trial and error, Google or waiting weeks for a reaction | Mostly: 12 of 18 named a real conflict |
| Trusts | People with similar skin (3 of 6): family, friends, TikTok creators; online reviews | Explanations of why a product suits them (top answer, 5 of 18) and dermatologists (4 of 18) |
| Uses AI for skincare | No (0 of 6; 1 distrusts it) | Often (11 of 18), including to check ingredient compatibility |
| Pain point | Buys products that don't suit them (4 of 6) | Still buys products that don't work (15 of 18 in the past year) |
| Main need | "Tell me what suits my skin, and warn me before I combine the wrong things." | "Show me exactly why this fits my skin, and let me check my products quickly." |

**Design priority:** the casual beginner. They gain the most from skin type guidance and conflict warnings, and they are the larger market (70% of adults don't know their skin type). Features for enthusiasts (a standalone conflict checker, detailed reasons) are added where they cost little.

## 5. Current state ✅ Evidence (from the code)
**What works today**
- 6-question quiz: skin type, concerns, budget, ingredient preferences, experience level, current actives
- Rule-based scoring of 292 products (60 hand-curated plus 232 from Kaggle) on skin type, concerns, budget and fragrance or alcohol preferences
- Routine builder with application order, a weekly mask suggestion, and a one-line "why" for each product
- 4 conflict rule sets: retinoids + AHA/BHA, retinoids + vitamin C, benzoyl peroxide + retinoids or vitamin C, niacinamide + pure vitamin C

**Gaps found in the code**
| Gap | Why it matters |
|---|---|
| The quiz asks users to pick their skin type, which 70% don't know. | The most important input is often a guess. |
| The quiz collects **current actives** and **experience level**, but the recommendation engine doesn't use either. | Conflicts are only checked among recommended products, not against what the user already uses, which is where most real clashes happen. Beginners get the same strong actives as experienced users. |
| The "why" text is often generic (e.g. "gentle, effective, and well-tolerated"). | Users can't tell why a product suits them, which weakens trust. |
| Skin types for Kaggle products are inferred from description keywords, and default to "normal" when no keyword matches. | Some products may be matched to the wrong skin types. Accuracy is unknown. |
| No analytics; the confidence rating on the results page isn't saved. | There's no way to know where people quit the quiz or whether the routine helped. |

## 6. Requirements
Priority: **P0** = must have for the next version, **P1** = should have, **P2** = nice to have.

| ID | Requirement | Priority | Rationale | Status |
|---|---|---|---|---|
| R1 | **Check conflicts against current actives.** Include the user's current actives in conflict detection and show which products clash. | P0 | Beginners don't check ingredients (0 of 6); 6 of 18 survey respondents didn't know a real conflict. | ✅ Shipped (M1) |
| R2 | **Track the quiz and results.** Log quiz start, steps reached, completion, confidence rating and clicks to retailers (anonymous), saved to Postgres. | P0 | Needed to measure every success metric. | ✅ Shipped (M1) |
| R3 | **Specific explanations.** Each "why" names the matched concern and the key ingredient that addresses it (e.g. "Has salicylic acid, which clears pores, for your acne concern"). | P0 | Top trust factor in the survey (5 of 18); a tester asked how results were calculated. | ✅ Evidence |
| R4 | **"How we picked these."** A short explanation on the results page of how products are scored and where conflict rules come from, with links to dermatology sources. | P0 | Same as R3; enthusiasts also trust dermatologists (4 of 18). | ✅ Evidence |
| R5 | **Work out skin type from easy questions.** Add questions on how skin feels after washing and by midday, plus "Not sure" on the skin type question. Show the inferred type with a reason and let users change it. | P0 | Only 2 of 9 survey answers clearly matched; 2 of 6 interviewees unsure; market data: 70% don't know their skin type. | 🟡 Early signal |
| R6 | **Standalone conflict checker → "Check my routine" (shipped Dec 2026).** Users add their current products (1,594 searchable, or paste an ingredient list) and get clashes, pore-clogging flags and skin-type fit. Original scope: "Check if your products work together": pick 2–4 ingredients or products and see conflicts, without taking the quiz. | P1 | 2 survey respondents used AI just to check ingredient compatibility; beginners use Google or trial and error. | 🟡 Early signal |
| R7 | **Reviews from people with similar skin.** Show customer reviews from the Kaggle data, preferring ones that mention the user's skin type. | P1 | Interviewees trust people with similar skin (3 of 6) and online reviews. | 🟡 Early signal |
| R8 | **Flag mini and travel sizes.** Suggest starting with a smaller size when one exists. | P1 | Several want to test before committing (3 mentions). | 🟡 Early signal |
| R9 | **Adjust for experience level.** Beginners get gentler products and at most one active. | P1 | Experience is collected but unused; primary persona is the beginner. | 🔬 To validate |
| R10 | **Check catalog data quality.** Spot-check 20–50 products against their real ingredient lists; fix or exclude bad entries. | P1 | Ingredient tags can't be traced to the cleaning script, and at least one looks wrong (a sunscreen tagged with glycolic acid). | ✅ Evidence |
| R11 | **Save and revisit routines.** | P2 | No evidence yet that people want accounts. | 🔬 To validate |
| R12 | **Cheaper alternatives with the same key ingredients.** | P2 | Price came up in interviews ("too expensive," "more variety for cheaper"). | 🔬 To validate |

## 7. User flow (next version)
```
Landing ─► Quiz (skin feel questions → skin type with "Not sure" → concerns → budget
            → preferences → experience → current actives)
        ─► Inferred skin type shown with a reason ("Oily T-zone, dry cheeks → combination")
        ─► AM + PM routine with specific "why" for each product
        ─► Conflict check against recommendations AND current actives
        ─► Confidence rating ─► Shop / save routine
```

## 8. Success metrics
Baselines don't exist yet; R2 (tracking) must ship first. Targets will be set once there are 2–4 weeks of baseline data.

| Metric | Definition | Baseline | Target |
|---|---|---|---|
| Quiz completion rate | Users who reach results ÷ users who start the quiz | TBD (R2) | TBD |
| Confidence rating | Average 1–5 rating on the results page | TBD (R2) | TBD |
| Conflicts caught | Share of routines where a conflict with the user's current actives is flagged | TBD (R1, R2) | Tracking only |
| Skin type agreement | How often inferred skin type matches the user's own answer when they give one | TBD (R5) | TBD |
| Product click-through | Users who click through to a retailer ÷ users who see results | TBD (R2) | TBD |

## 9. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Users treat recommendations as medical advice | Clear "not medical advice" note; suggest a dermatologist for persistent problems such as severe acne or rashes. |
| Wrong skin type inference leads to unsuitable products | Show the inferred type and the reason, and let users change it. |
| Inaccurate product data from keyword rules | Data quality check (R10) before relying on Kaggle products. |
| Conflict rules miss real interactions | Base rules on published dermatology guidance and cite sources; present them as general guidance. |
| Collecting skin information raises privacy concerns | Keep analytics anonymous; don't store quiz answers with identities unless the user saves a routine. |

## 10. Open questions
1. Does the skin type finding hold with more people? Only 9 survey responses included the skin type question. (R5)
2. Would casual beginners use a standalone conflict checker, or only enthusiasts? (R6)
3. Do people want accounts and saved routines, or a quick one-time answer? (R11)
4. Do the findings differ for people outside ages 21–37, or by gender? (The forms didn't ask about gender.)

## 11. Milestones
| Milestone | Scope |
|---|---|
| M1 | R2 tracking + R1 conflict check with current actives |
| M2 | User research → PRD v1 ✅ |
| M3 | Fixes from usability round 1 (see `research/05-usability-test-findings.md`): R3 plain-language explanations ✅, R6 standalone conflict checker ✅, R9 starter routine ✅ (A/B tested), R10 unsupported ingredient tags removed ✅, Amazon links ✅, redesign ✅. Still to do: R4, R5. |
| M3.5 | Usability round 2 (3–5 new people, same script) on the new version; compare with round 1 |
| M4 | Launch to real users; collect 2–4 weeks of baseline metrics |
| M5 | R6–R10; usability tests with 5 people; measure against baseline (case study Step 4) |

## Changelog
- **v1.2 (Dec 2026):** Catalog grown from 292 to 2,025 recommendable products by importing 1,733 Sephora products with full ingredient lists, ratings and reviews (R10 data quality). Ratings act as a tie-breaker in recommendations (fit to skin type and concerns always comes first); poorly reviewed products are penalized; strong actives rank lower for beginners. Products page gets search, rating sort and batched loading. Tracking endpoint hardened against spam.
- **v1.1 (Dec 2026):** Usability round 1 (3 people): retinol conflict task completed easily by 0 of 3, confidence 3.3/5, Shop links distrusted by 2 of 3, 6-step routine too long. Shipped M3 in response: plain-language "why" text covering every concern plus an ingredient glossary, concern-coverage note, clearer conflict cards, standalone conflict checker, starter vs. full routine A/B test, products that duplicate or clash with current actives scored down, Amazon search links, unsupported active-ingredient tags removed, two quiz bugs and the typewriter bug fixed, full visual redesign.

### A/B test plan (starter vs. full routine)
- **Assignment:** each browser is randomly assigned `starter` or `full` (50/50), stored in localStorage and logged as a `variant` event.
- **Primary metric:** product click-through (sessions with a `product_click` ÷ sessions with `quiz_complete`). **Secondary:** confidence rating, switches between views (`routine_view`).
- **Sample size:** detecting a lift from 20% to 30% click-through at 5% significance and 80% power needs about 290 completed quizzes per group. Below about 100 per group, results are reported as directional only.
- **v1 (Dec 2026):** Updated from user research: research-based personas (casual beginner, skincare enthusiast); explanations moved to P0; new requirements for a standalone conflict checker, similar-skin reviews and mini sizes; requirements renumbered.
- **v0.2 (Dec 2026):** Removed the demo cart, checkout and account sign-up (they collected details but did nothing); products now link out to retailers, with click tracking. Added a not-medical-advice note.
- **v0.1 (Dec 2026):** M1 shipped in code: R1 (conflict check against current actives) and R2 (anonymous event tracking).
- **v0 (Dec 2026):** first draft from market research and a review of the current code.
