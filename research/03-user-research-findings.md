# Step 2: User research findings

**Method:** two Google Forms, December 12–15, 2026 ([plan](02-user-research-plan.md)).
- **Written interviews** (open-ended): shared with friends and classmates.
- **Multiple-choice survey:** posted on Reddit.

**This is exploratory research.** The samples are small, so results are reported as counts ("12 of 18"), not percentages, and should be read as early signals rather than proof. The survey stays open; these findings will be updated if more responses arrive.

## Data cleaning

| | Received | Removed | Usable |
|---|---|---|---|
| Written interviews | 8 | 1 blank, 1 under 18 | **6** (ages 21–30) |
| Reddit survey | 21 | 1 junk (typed "28" in every answer), 2 don't use skincare (one also under 18) | **18** (ages 21–37, median 28.5) |

**Responses to treat with caution (kept, but checked):** in the survey, 2 responses contain the same advertising text and 2 others have nearly identical wording, so they may be duplicates or bots. Every finding below was re-checked with those 4 removed (**14 responses**); where that changes the count, both numbers are shown.

**Not in the analysis:** names (participants are P1–P6), and all answers from anyone under 18.

**Limitation:** the skin type question was added to the survey partway through, so only **9** survey responses have it.

## Two different groups

The two forms reached different people, and they behave differently:

| | Reddit survey (18) | Written interviews (6) |
|---|---|---|
| Who | Mostly mid-20s to 30s, follow skincare online | Friends and classmates, mostly early 20s |
| Know which ingredients clash | **12 of 18** named a real conflict; 6 were unsure or wrong | **0 of 6** check ingredients before combining |
| Have used AI for skincare advice | **11 of 18** (7 of 14 after removing suspect responses) | **0 of 6**; 1 doesn't trust it |
| Main source of advice | Explanations, dermatologists, known brands | Family, friends, TikTok, online reviews |

This split shapes the personas in PRD v1: a **casual beginner** and a **skincare enthusiast** need different things from Cross Cleanse.

## Results by hypothesis

### H1: People can't reliably name their skin type, but can describe how their skin behaves
**Partly supported (small sample).**
- Survey (9 with the skin type question): only **2 of 9** gave a skin type that clearly matches how they described their skin after washing and by midday. 1 answered "Not sure," 1 clearly didn't match ("Dry," but skin feels normal all day), and 5 gave answers that point in different directions (for example normal after washing but dry and flaky by midday). One of those 5, who said "Combination" and described tight skin after washing with an oily T-zone by midday, is arguably consistent.
- Interviews: **2 of 6** were unsure. P3 picked two types ("normal and combination"). P4: *"I wouldn't be overly sure as it differs depending on the day."*
- Several people said their skin changes from day to day, which a single fixed label doesn't capture.

> The match check uses common skin-type descriptions, not a diagnosis.

### H2: Uncertainty stops people at the moment of buying
**Supported.**
- **15 of 18** survey respondents bought at least one product in the past year that didn't work for them; **7 of 18** bought three or more (11 of 14 and 5 of 14 after removing suspect responses).
- **4 of 6** interviewees bought something that didn't suit their skin. Two gave the product away to their mom.
- **4 of 6** described hesitating before buying: P1 found sites *"not specific enough,"* P3 *"wasn't sure if it would work for me because I couldn't test it,"* P4 wasn't sure about a cleanser because of sensitive skin, and P6 decided against a product because it was *"too expensive and I hadn't heard of the brand before."*

### H3: People trust a recommendation more when it explains why it suits them
**Supported in the survey; interviewees rely on people and reviews.**
- Survey: **"It explains why it suits my skin" was the top answer (5 of 18)**, followed by dermatologist recommendation (4), a brand they know (3), someone with similar skin (2), and trying a sample first (2).
- Interviews: trust comes from people, especially people with similar skin. **3 of 6** said this directly. P3: *"my mom, because we have similar skin."* P5 buys *"if the person advertising it matches similar to me."* P6 relies on *"comparing online reviews."*

### H4: People don't know which products clash
**Supported for casual users; enthusiasts mostly know.**
- Survey: **12 of 18** named a real conflict (retinol with AHA/BHA, strong vitamin C or benzoyl peroxide). **6 of 18** were unsure or picked a pair that is generally safe (niacinamide with hyaluronic acid).
- Interviews: **0 of 6** check ingredients. Their methods: *"wait… three weeks"* to see if there's a reaction, *"trial and error,"* Google, TikTok, and *"make sure they aren't the same type of product."* P6: *"haven't really considered this before."*
- **2 survey respondents used AI only once, to check whether two ingredients work together**, which is exactly what Cross Cleanse's conflict check does.

### H5 (new): People want to try a product small before committing
**Early signal.**
- 2 survey respondents chose "trying a sample first."
- P4 bought a gift set *"with loads of minis"* to test; P3 couldn't test before buying.

## What this means for Cross Cleanse

| Finding | Product decision |
|---|---|
| "Explains why it suits my skin" is the top trust factor | **Specific explanations are P0:** name the ingredient and what it does for this person's concern. Add a short "How we picked these." |
| Casual users don't check ingredients; a third of enthusiasts are unsure too | **Keep the conflict check, aimed at beginners** as a safety net. Offer it as a standalone tool ("Check if your products work together"), since some enthusiasts already use AI for exactly that. |
| Trust comes from people with similar skin and from reviews | **Show customer reviews** from the Kaggle data, starting with reviews that mention the user's skin type. |
| Many can't confidently name their skin type | **Work out skin type from easy questions,** and add a "Not sure" option. More data needed (only 9 responses). |
| People want to test before committing | **Flag travel or mini sizes** when available. |
| Casual users don't use or trust AI; many enthusiasts do | **Don't lead with "AI."** Lead with clear reasons and dermatology-based rules. |

## What we still don't know
- Whether the skin type finding holds with more people (only 9 survey responses have the skin type question).
- Whether casual users, the group that most needs the conflict check, would actually use a standalone checker.
- How people outside ages 21–37 choose skincare. The forms didn't ask about gender, so it's unknown whether the findings differ by gender.
