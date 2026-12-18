# Usability Test Script — Round 2

**Goal:** check whether the M3 changes fixed what round 1 found ([findings](05-usability-test-findings.md)), and test the new "Check my routine" feature.
**Participants:** 2–3 people who did **not** take part in round 1. Age 18+, use at least one skincare product. At least one should be a skincare beginner.
**Where:** the live site, https://cross-cleanse.onrender.com, on their own laptop or phone if possible.
**Time:** about 15 minutes each.
**You need:** this script, a timer (your phone), and the notes sheet at the bottom.

> Tasks T1–T5 are worded the same as round 1 so the results can be compared directly. T6 is new.

---

## Before you start (read aloud)

"Thanks for helping. I'm testing a website, not you, so there are no wrong answers. If something is confusing, that's exactly what I need to know. Please think out loud as you go: say what you're looking at, what you expect to happen, and anything that surprises you. I won't help during the tasks, but you can ask questions at the end. Is it okay if I take notes?"

Open https://cross-cleanse.onrender.com on the homepage and hand it over.

**Write down the start time.** Your test visits go into the site's tracking data, and the time lets you exclude them from the analysis later.

---

## Tasks

Read each task aloud, start the timer, and stop it when they finish or give up. Don't hint. If they're stuck for 2 minutes, say "Let's move on" and mark it **not completed**.

**T1. Take the quiz**
"Find out what skincare routine would suit your skin."
- Success: reaches the routine page.
- Watch for: confusion on any question, especially Q6 ("Do you already use any of these?").

**T2. Understand the picks**
"Look at your results. Why do you think each product was picked for you?"
- Success: explains at least one product's reason **and** what one ingredient does (from "What's in it").
- Round 1: 3 of 3 named the concern; 0 of 3 could say what an ingredient does.

**T3. Check for a clash with retinol**
"Imagine you already use a retinol serum. Check whether this new routine is safe to use with it."
- Success: finds a way to check (the quiz question about current products, or "Check my routine") and can say what to avoid.
- Round 1: **0 of 3 completed easily** (1 couldn't finish, 2 had difficulty).

**T4. Find a cheap cleanser**
"Find a cleanser under $15 that works for oily skin."
- Success: finds one.
- Round 1: 3 of 3 completed, 10–28 seconds.

**T5. Go buy one**
"Say you want to buy one of these products. What would you do?"
- Success: clicks "Search on Amazon" and recognizes the product on the page that opens.
- Round 1: 2 of 3 were unhappy that the link went to a search page instead of the product.

**T6. Check your real routine (new)**
"Add 2 or 3 skincare products you actually use, and tell me what the site says about them."
- Success: adds at least 2 products (by searching or pasting the ingredient list), runs the check, and can explain one result in their own words.
- Watch for: products they can't find, whether they find "Paste its ingredient list", and whether they trust or doubt the warnings.

---

## Wrap-up questions

1. "On a scale of 1 to 5, how confident are you that this routine would suit your skin?" Ask why. *(Round 1 average: 3.3)*
2. "What was the most confusing part?"
3. "Did the results page feel like too much, too little, or about right?" Ask whether they noticed the **Starter / Full routine** switch, and which they'd use.
4. "Was 'Check my routine' useful? Would you use it before buying something new?"
5. "Is there anything you wish the site told you?"

Thank them. Don't explain the "right answers" until after you've finished your notes.

---

## Notes sheet (one per person)

```
Participant: P__   Age: __   Gender: __   Skincare experience: beginner / some / experienced
Device: laptop / phone        Start time: __:__ (to exclude from tracking data)

T1 Quiz            time ____   done? Y / N / with difficulty   notes:
T2 Why picked      time ____   done? Y / N / with difficulty   could explain an ingredient? Y / N   notes:
T3 Retinol clash   time ____   done? Y / N / with difficulty   how did they check? quiz Q6 / Check my routine / other   notes:
T4 Cheap cleanser  time ____   done? Y / N / with difficulty   notes:
T5 Buy one         time ____   done? Y / N / with difficulty   recognized product on Amazon? Y / N   notes:
T6 Real routine    time ____   done? Y / N / with difficulty   searched / pasted?   products not found: ____   notes:

Confidence (1–5): __   why:
Most confusing:
Results page: too much / too little / about right     Noticed Starter/Full switch? Y / N
Check my routine useful? Y / N   why:
Wishes:
Best quotes (word for word):
```

---

## After the sessions

1. Fill in the comparison table:

| Measure | Round 1 (n=3) | Round 2 (n=__) |
|---|---|---|
| T2: can explain an ingredient | 0 of 3 | |
| T3: completed easily | 0 of 3 | |
| T5: recognized the product after clicking | 1 of 3 | |
| T6: ran a real routine check | (new) | |
| Average confidence (1–5) | 3.3 | |

2. List any **new** problems, with quotes.
3. Send the notes to Claude (photos of handwritten notes are fine) to write up `07-usability-test-findings-round2.md`.

With 2–3 people, these results show direction, not statistics. Say so in the case study ("early evidence the fixes worked"), alongside the larger tracking data.
