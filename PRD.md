# Cross Cleanse: Product Requirements Document

| | |
|---|---|
| **Version** | v0 (draft, written before user research results) |
| **Owner** | Drishya Sanghavi |
| **Last updated** | December 2026 |
| **Status** | Requirements are hypotheses until [Step 2 user research](../research/02-user-research-plan.md) is complete |

> **How to read this draft:** sections marked **✅ Evidence** are backed by market research or the current code. Sections marked **🔬 To validate** are assumptions that the user research will confirm, change or remove. This PRD will be revised to v1 after the research.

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
- Real payments. Checkout stays a demo.

## 4. Target users 🔬 To validate
| Persona | Description | Main need |
|---|---|---|
| **The beginner** | 18–25, buys skincare from social media recommendations, unsure of skin type | "Just tell me what to buy and in what order." |
| **The overwhelmed shopper** | Has tried many products, has a drawer of things that didn't work | "Stop me from wasting money on the wrong products." |
| **The ingredient-curious user** | Uses actives like retinol or acids, worries about mixing them | "Tell me what's safe to combine with what I already use." |

These personas come from the market research and will be replaced with research-based personas after Step 2.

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
| R1 | **Check conflicts against current actives.** Include the user's current actives from the quiz in conflict detection and show which of their existing products clash with the recommendations. | P0 | 59% are unsure what can be combined; the answer is already collected but ignored. | ✅ Evidence |
| R2 | **Track the quiz and results.** Log quiz start, each step reached, completion, and the confidence rating (anonymous, no personal data). | P0 | Needed to measure every success metric below. | ✅ Evidence |
| R3 | **Work out skin type from easy questions.** Add 2–3 questions about how skin feels and looks (e.g. after washing, by midday) and a "Not sure" option on the skin type question. Infer skin type when the user is unsure or their answers disagree. | P0 | 70% don't know their skin type. | 🔬 To validate (H1) |
| R4 | **Specific explanations.** Each "why" names the matched concern and the key ingredient that addresses it (e.g. "Has salicylic acid, which clears pores, for your acne concern"). | P1 | Trust depends on understanding why. | 🔬 To validate (H3) |
| R5 | **Adjust for experience level.** Beginners get gentler products and at most one active; experienced users can get more. | P1 | Experience is collected but unused; strong actives can irritate beginners. | 🔬 To validate |
| R6 | **Check catalog data quality.** Hand-label a random sample of 30–50 Kaggle products and measure how often the keyword rules assign the right skin types and concerns; fix the rules or exclude low-confidence products. | P1 | Recommendations are only as good as the product data. | ✅ Evidence |
| R7 | **Save and revisit routines.** Signed-in users can save a routine and see it later. | P2 | Supports returning users; depends on whether people want accounts. | 🔬 To validate |
| R8 | **Ingredient-based similarity.** Recommend alternatives with similar key ingredients ("cheaper option with the same actives"). | P2 | Helps budget-conscious users; also makes "ingredient analysis" a real capability. | 🔬 To validate |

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
| Skin type agreement | How often inferred skin type matches the user's own answer when they give one | TBD (R3) | TBD |
| Product click-through | Users who click at least one recommended product ÷ users who see results | TBD (R2) | TBD |

## 9. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Users treat recommendations as medical advice | Clear "not medical advice" note; suggest a dermatologist for persistent problems such as severe acne or rashes. |
| Wrong skin type inference leads to unsuitable products | Show the inferred type and the reason, and let users change it. |
| Inaccurate product data from keyword rules | Data quality check (R6) before relying on Kaggle products. |
| Conflict rules miss real interactions | Base rules on published dermatology guidance and cite sources; present them as general guidance. |
| Collecting skin information raises privacy concerns | Keep analytics anonymous; don't store quiz answers with identities unless the user saves a routine. |

## 10. Open questions (answered by Step 2 research)
1. Can people describe how their skin behaves even when they can't name their skin type? (H1)
2. Where does uncertainty stop people: researching or buying? (H2)
3. What makes a recommendation trustworthy: explanation, ratings, dermatologists or brands? (H3)
4. How common are bad product combinations, and do people know which ones to avoid? (H4)
5. Do people want accounts and saved routines, or a quick one-time answer?

## 11. Milestones
| Milestone | Scope |
|---|---|
| M1 | R2 tracking + R1 conflict check with current actives |
| M2 | User research complete → PRD v1 (update personas, requirements, priorities) |
| M3 | R3 skin type inference + R4 specific explanations |
| M4 | R5, R6; measure against baseline (case study Step 4) |

## Changelog
- **v0 (Dec 2026):** first draft from market research and a review of the current code.
