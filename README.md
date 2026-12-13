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
- **Conflict detection:** 4 rule sets that catch risky combinations, such as retinoids with AHA/BHA, retinoids or benzoyl peroxide with vitamin C, and niacinamide with pure vitamin C, with a tip for each
- **"Why" for every product:** a one-sentence reason each product was chosen
- **Shop:** 292 products, filterable by skin type, product type, price, concern and preferences (checkout is a demo; no payment is processed)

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

## Project structure
```
app.py                  Flask app: scoring, routine builder, conflict detection, API routes
scripts/clean_data.py   Cleans the Kaggle data into data/products_catalog.json
data/                   Product catalogs (curated + Kaggle)
templates/, static/     Front end (HTML, CSS, JavaScript)
research/               Case study research
docs/                   PRD and screenshots
```

## Case study

| Step | Status |
|---|---|
| 1. [Market research](research/01-market-research.md): how many people struggle to choose skincare | Done |
| 2. [User research](research/02-user-research-plan.md): why they struggle | Plan ready |
| 3. Product requirements (PRD) and design decisions | To do |
| 4. Validation: modeling and testing | To do |
| 5. Results and next steps | To do |

## Built with
Python, Flask, pandas, NumPy, JavaScript, HTML/CSS, deployed on Render with Gunicorn.
