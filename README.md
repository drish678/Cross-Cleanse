# Cross Cleanse

A skincare web app that turns a 6-question quiz into a personalized morning and evening routine, flags ingredient combinations that shouldn't be used together, and explains why each product was picked.

**Live site:** https://cross-cleanse.onrender.com/

![Cross Cleanse home page](docs/screenshot-home.png)

## The problem
70% of U.S. adults aged 18–40 don't know their skin type, and 80% don't know which ingredients to look for in a cleanser ([CeraVe survey, 2021](research/01-market-research.md)). 59% aren't sure which products can be used together. People buy products that don't suit them, combine ingredients that irritate their skin, and give up.

## What it does
- **Skin quiz:** 6 questions on skin type, concerns, budget, ingredient preferences, experience level and current actives
- **Product scoring:** each product is scored on how well its skin types and concerns match the user's answers, with penalties for budget mismatches and for fragrance or alcohol when the user wants to avoid them
- **Routine builder:** picks the best-scoring product for each step and sequences them: cleanse → tone → treat → eye → moisturize → protect
- **Conflict detection:** checks the recommended products against each other *and* against the actives the user already uses, with 4 rule sets that catch risky combinations, such as retinoids with AHA/BHA, retinoids or benzoyl peroxide with vitamin C, and niacinamide with pure vitamin C, with a tip for each
- **"Why" for every product:** a one-sentence reason each product was chosen
- **Anonymous usage tracking:** logs quiz starts, steps reached, completions, the confidence rating and clicks to retailers with a random per-visit ID (no names or quiz answers), to measure quiz completion
- **Shop:** 292 products, filterable by skin type, product type, price, concern and preferences. Cross Cleanse doesn't sell anything: each product links to an Amazon search for that exact product, and clicks are tracked anonymously

## Data
- **60 hand-curated products** from widely available brands (`data/products.json`)
- **232 products from Kaggle:** the [Skin Care dataset by taniadh](https://www.kaggle.com/datasets/taniadh/skin-care), scraped from Soko Glam, with product listings and customer reviews (`data/products_catalog.json`)

The Kaggle data has no skin-type, concern or ingredient fields, so `scripts/clean_data.py` derives them from each product's description using keyword rules. It also converts prices into budget tiers, maps product types to routine steps, and attaches review counts and sample reviews.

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
| 4. Validation: [usability test round 1](research/05-usability-test-findings.md) → M3 fixes; A/B test and modeling | In progress |
| 5. Results and next steps | To do |

## Built with
Python, Flask, pandas, NumPy, PostgreSQL, SQL, JavaScript, HTML/CSS, deployed on Render with Gunicorn.
