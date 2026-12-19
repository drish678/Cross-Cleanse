# Cross Cleanse

A skincare web app that turns a 6-question quiz into a personalized morning and evening routine, flags ingredient combinations that shouldn't be used together, and explains why each product was picked.

**Live site:** https://cross-cleanse.onrender.com/

![Cross Cleanse home page](docs/screenshot-home.png)

| Your routine | Ingredients |
|---|---|
| ![Your routine page](docs/screenshot-routine.png) | ![Ingredients page](docs/screenshot-ingredients.png) |

## The problem
70% of U.S. adults aged 18–40 don't know their skin type, and 80% don't know which ingredients to look for in a cleanser ([CeraVe survey, 2021](research/01-market-research.md)). 59% aren't sure which products can be used together. People buy products that don't suit them, combine ingredients that irritate their skin, and give up.

## What it does
- **Skin quiz:** 6 questions on skin type, concerns, budget, ingredient preferences, experience level and current actives
- **Product scoring:** each product is scored on how well its skin types and concerns match the user's answers, with penalties for budget mismatches and for fragrance or alcohol when the user wants to avoid them
- **Routine builder:** picks the best-scoring product for each step and sequences them: cleanse → tone → treat → eye → moisturize → protect
- **Conflict detection:** checks the recommended products against each other *and* against the actives the user already uses, with 4 rule sets that catch risky combinations, such as retinoids with AHA/BHA, retinoids or benzoyl peroxide with vitamin C, and niacinamide with pure vitamin C, with a tip for each
- **"Why" for every product:** a one-sentence reason each product was chosen
- **Anonymous usage tracking:** logs quiz starts, steps reached, completions, the confidence rating and clicks to retailers with a random per-visit ID (no names or quiz answers), to measure quiz completion
- **Ingredients page:** the most common ingredients across 1,733 real labels, what each does in plain words, and links to dermatologist sources (American Academy of Dermatology, DermNet, Cleveland Clinic)
- **Shop:** 1,869 products, filterable by skin type, product type, price, concern and preferences. Cross Cleanse doesn't sell anything: each product links to an Amazon search for that exact product, and clicks are tracked anonymously

## Check my routine
Add the products you already use (search 3,000+ products, or paste any ingredient list, for example from an Amazon product page). `routine_check.py` flags:
- **Clashes between products**, using the same 4 conflict rules as the quiz, plus doubling up on retinol or exfoliating acids
- **Ingredients commonly reported to clog pores** (comedogenic ratings of 4–5), shown as a warning for oily, combination or breakout-prone skin
- **Skin-type fit:** whether the seller labels the product for your skin type, plus fragrance, essential oils and drying alcohol for sensitive or dry skin

Pore-clogging ratings come mostly from older lab tests and depend on concentration, so the site presents them as "watch for breakouts", not a verdict.

## Data
- **1,733 Sephora products (2023), of which 1,577 are shown** with full ingredient lists, US prices, ratings and review counts: [Sephora Products and Skincare Reviews](https://www.kaggle.com/datasets/nadyinky/sephora-products-and-skincare-reviews) by Nady Inky. Only face-routine products with a real ingredient list are kept (cleansers, toners, serums, eye care, moisturizers, sunscreen, masks, exfoliators, oils). Sephora's "Good for" and "Best for" labels map to the quiz's concerns and skin types; key ingredients are detected from the full list. Converted by `scripts/import_sephora_2023.py` into `data/sephora_2023.json`. Minis, jumbo and limited editions, sets, refills and items that were out of stock (156 products) are kept out of the shop because Sephora often no longer sells them. Each product links to its exact Sephora page (`sephora.com/product/<id>`), with a Sephora search and an Amazon search as fallbacks.
- **60 hand-curated products** from widely available brands (`data/products.json`)
- **1,302 Sephora products with full ingredient lists** for the routine checker: the [Cosmetics datasets by kingabzpro](https://www.kaggle.com/datasets/kingabzpro/cosmetics-datasets) (1,472 products with ingredients and skin-type labels; 170 without a real ingredient list were dropped). Converted by `scripts/import_sephora.py` into `data/sephora_products.json`.
- **232 products from Kaggle:** the [Skin Care dataset by taniadh](https://www.kaggle.com/datasets/taniadh/skin-care), scraped from Soko Glam, with product listings and customer reviews (`data/products_catalog.json`)

The Kaggle data has no skin-type, concern or ingredient fields, so `scripts/clean_data.py` derives them from each product's description using keyword rules. It also converts prices into budget tiers, maps product types to routine steps, and attaches review counts and sample reviews.

## Design
- Soft icy-blue and pink palette, Raleway type, frosted-glass panels
- **Mascot:** an AI-generated bubble created by the project author, softened in `scripts/` to suit the palette
- **Glass objects and small bubbles:** original 3D renders made with the ray-marchers in `scripts/render_glass.c` and `scripts/render_glass_scenes.c` (no stock images)
- Apple-style scroll animations on every page, switched off for people who ask their device to reduce motion
- Every text element is checked against the pixels actually behind it, on desktop and phone, and passes WCAG AA contrast
- The home page "Your routine" window is a real screenshot of the results page, regenerated with `scripts/make_showcase.py`

## How it works
```
Quiz answers ──► score every product ──► best product per routine step ──► conflict check ──► AM + PM routine
                 (skin type, concerns,                                      (4 rule sets)       with a "why"
                  budget, preferences)                                                          for each pick
```

## Run it locally
```bash
pip install -r requirements.txt
python app.py
# open http://localhost:5001
```

To rebuild the product catalog from the raw Kaggle data, download the dataset, put `productlist.csv` and `productReviews.csv` in `data/raw/`, then run:
```bash
python scripts/clean_data.py
```

## Usage tracking and metrics
The site logs anonymous events (quiz start, steps reached, completion, confidence rating, clicks to retailers, A/B variant, starter/full view switches, conflict-checker runs) with a random per-visit ID. No names or quiz answers are stored.

- **With `DATABASE_URL` set** (a Postgres connection string, e.g. from a free Neon or Supabase database), events are saved to an `events` table, which is created automatically.
- **Without it**, events go to `data/events.jsonl`, which Render wipes on restart.

The SQL for each product metric (completion rate, drop-off by step, confidence, click-through, weekly trend) is in [`sql/metrics.sql`](sql/metrics.sql).

## Project structure
```
app.py                  Flask app: scoring, routine builder, conflict detection, API routes
routine_check.py        "Check my routine": clashes, pore-clogging and skin-type checks
scripts/import_sephora.py  Converts the Sephora dataset into data/sephora_products.json
scripts/clean_data.py   Cleans the Kaggle data into data/products_catalog.json
data/                   Product catalogs (curated + Kaggle)
templates/, static/     Front end (HTML, CSS, JavaScript)
research/               Case study research
docs/                   PRD and screenshots
sql/                    SQL queries for product metrics
```

## Case study

| Step | Status |
|---|---|
| 1. [Market research](research/01-market-research.md): how many people struggle to choose skincare | Done |
| 2. User research: [plan](research/02-user-research-plan.md) and [findings](research/03-user-research-findings.md) | Done (exploratory) |
| 3. [Product requirements (PRD)](docs/PRD.md) and design decisions | v1.1 |
| 4. Validation: [usability test round 1](research/05-usability-test-findings.md) → M3 fixes → [round 2 script](research/06-usability-test-script-round2.md); A/B test and modeling | In progress |
| 5. Results and next steps | To do |

## Built with
Python, Flask, pandas, NumPy, PostgreSQL, SQL, JavaScript, HTML/CSS, deployed on Render with Gunicorn.


## Ingredients page

`/api/ingredient-guide` counts how often common ingredients appear on the 1,733 full labels in the Sephora 2023 dataset (`ingredient_guide.py`). Active ingredients link to dermatologist-written or reviewed pages from the American Academy of Dermatology, DermNet and Cleveland Clinic. This is general information, not medical advice.


## Products we don't carry (Open Beauty Facts)

When "Check my routine" finds fewer than 4 matches in our catalog (common for drugstore and Amazon brands), the server also searches [Open Beauty Facts](https://world.openbeautyfacts.org), a free, open cosmetics database. Its data is available under the Open Database License, so results are labelled with the source. See `external_products.py`: answers are cached for 6 hours, requests time out after 4 seconds, and if the database is unreachable the search simply shows our own results. Anything still missing can be added by pasting its ingredient list.
