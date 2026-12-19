"""Import skincare products from the Kaggle dataset "Sephora Products and Skincare
Reviews" (Nady Inky, 2023; product_info.csv) into data/sephora_2023.json.

Keeps face-routine products with a real ingredient list, maps Sephora's labels
onto the quiz's skin types and concerns, detects key ingredients from the full
ingredient list, and keeps rating and review counts.

Usage:  python scripts/import_sephora_2023.py path/to/product_info.csv
"""
import ast, csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import routine_check as rc  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'sephora_2023.json')

# Sephora tertiary category -> (Cross Cleanse type, routine step)
TYPE = {
    'Face Wash & Cleansers': ('Cleanser', 1), 'Makeup Removers': ('Cleanser', 1),
    'Toners': ('Toner', 2), 'Mists & Essences': ('Toner', 2),
    'Exfoliators': ('Exfoliator', 2), 'Facial Peels': ('Exfoliator', 2),
    'Face Serums': ('Serum', 3), 'Blemish & Acne Treatments': ('Serum', 3), 'Anti-Aging': ('Serum', 3),
    'Eye Creams & Treatments': ('Eye Care', 4),
    'Moisturizers': ('Moisturiser', 5), 'Night Creams': ('Moisturiser', 5), 'Face Oils': ('Oil', 5),
    'Face Sunscreen': ('SPF', 6),
    'Face Masks': ('Mask', 7), 'Sheet Masks': ('Mask', 7),
}

GOOD_FOR = {
    'Dryness': 'dryness', 'Dullness/Uneven Texture': 'dullness', 'Anti-Aging': 'aging',
    'Loss of firmness': 'aging', 'Pores': 'pores', 'Dark Circles': 'dark circles',
    'Acne/Blemishes': 'acne', 'Dark spots': 'hyperpigmentation', 'Redness': 'redness',
}
SKIN = {'Dry': 'dry', 'Oily': 'oily', 'Combo': 'combination', 'Combination': 'combination', 'Normal': 'normal'}

# INCI pattern -> (display name used in the ingredient glossary, canonical tag, concerns it supports)
KEY = [
    (r'\bretinol\b', 'Retinol', 'retinol', ['aging']),
    (r'\bretinal\b|retinaldehyde', 'Retinal', 'retinal', ['aging']),
    (r'hydroxypinacolone retinoate|retinyl propionate', 'Retinol', 'retinol', ['aging']),
    (r'\bbakuchiol\b', 'Bakuchiol', 'bakuchiol', ['aging']),
    (r'\bascorbic acid\b|ascorbyl glucoside|ethyl ascorbic|tetrahexyldecyl ascorbate|ascorbyl phosphate', 'Vitamin C', 'vitamin c', ['hyperpigmentation', 'dullness']),
    (r'\bniacinamide\b', 'Niacinamide', 'niacinamide', ['pores', 'redness', 'hyperpigmentation']),
    (r'\bsalicylic acid\b', 'Salicylic Acid', 'salicylic acid', ['acne', 'pores']),
    (r'\bglycolic acid\b', 'Glycolic Acid', 'glycolic acid', ['dullness', 'hyperpigmentation']),
    (r'\blactic acid\b', 'Lactic Acid', 'lactic acid', ['dullness']),
    (r'\bmandelic acid\b', 'Mandelic Acid', 'mandelic acid', ['dullness', 'acne']),
    (r'benzoyl peroxide', 'Benzoyl Peroxide', 'benzoyl peroxide', ['acne']),
    (r'\balpha[- ]arbutin\b|\barbutin\b', 'Alpha Arbutin', 'alpha arbutin', ['hyperpigmentation']),
    (r'tranexamic acid', 'Tranexamic Acid', 'tranexamic acid', ['hyperpigmentation']),
    (r'azelaic acid', 'Azelaic Acid', 'azelaic acid', ['acne', 'redness']),
    (r'\bpeptide|palmitoyl|acetyl hexapeptide|copper tripeptide', 'Peptides', 'peptides', ['aging']),
    (r'\bsodium hyaluronate\b|\bhyaluronic acid\b', 'Hyaluronic Acid', 'hyaluronic acid', ['dryness']),
    (r'\bceramide', 'Ceramides', 'ceramides', ['dryness', 'redness']),
    (r'\bsqualane\b', 'Squalane', 'squalane', ['dryness']),
    (r'centella asiatica', 'Centella Asiatica', 'centella asiatica', ['redness']),
    (r'madecassoside', 'Madecassoside', 'madecassoside', ['redness']),
    (r'\ballantoin\b', 'Allantoin', 'allantoin', ['redness']),
    (r'beta-glucan', 'Beta-Glucan', 'beta-glucan', ['redness', 'dryness']),
    (r'avena sativa|colloidal oatmeal', 'Oat Extract', 'oat extract', ['redness']),
    (r'aloe barbadensis', 'Aloe Vera', 'aloe vera', ['redness']),
    (r'\bpanthenol\b', 'Panthenol', 'panthenol', ['dryness']),
    (r'\bcaffeine\b', 'Caffeine', 'caffeine', ['dark circles']),
    (r'zinc oxide', 'Zinc Oxide', 'zinc oxide', []),
    (r'\bzinc pca\b', 'Zinc PCA', 'zinc pca', ['acne', 'pores']),
    (r'kaolin', 'Kaolin Clay', 'kaolin clay', ['pores']),
    (r'melaleuca alternifolia', 'Tea Tree', 'tea tree', ['acne']),
    (r'camellia sinensis', 'Green Tea', 'green tea', ['redness']),
    (r'snail secretion', 'Snail Mucin', 'snail mucin', ['dryness']),
    (r'butyrospermum parkii|shea butter', 'Shea Butter', 'shea butter', ['dryness']),
    (r'propolis', 'Propolis', 'propolis', ['redness']),
    (r'\badenosine\b', 'Adenosine', 'adenosine', ['aging']),
]


# Ingredients strong or specific enough to count as treating a concern. Mild soothing or
# moisturizing extras (aloe, allantoin, shea...) still show in "What's in it" but don't
# tag the product, so concern matches stay meaningful.
TARGETED = {'retinol', 'retinal', 'bakuchiol', 'vitamin c', 'niacinamide', 'salicylic acid', 'glycolic acid',
            'lactic acid', 'mandelic acid', 'benzoyl peroxide', 'alpha arbutin', 'tranexamic acid', 'azelaic acid',
            'peptides', 'hyaluronic acid', 'ceramides', 'caffeine', 'zinc pca', 'centella asiatica', 'madecassoside'}


def parse_ingredients(raw):
    try:
        parts = ast.literal_eval(raw)
    except Exception:
        return []
    if not isinstance(parts, list):
        return []
    parts = [p.strip() for p in parts if isinstance(p, str) and p.strip()]
    if not parts:
        return []
    if any(p.rstrip().endswith(':') for p in parts) or len(parts) > 3 and sum(p.count(',') > 5 for p in parts) > 1:
        main = max(parts, key=lambda p: p.count(','))   # several variants listed: keep the main list
    else:
        main = ' '.join(parts)                           # one list wrapped across lines
    ings = rc.split_inci(main)
    return ings if len(ings) >= 5 else []


def highlights(raw):
    try:
        return ast.literal_eval(raw) if raw else []
    except Exception:
        return []


def tier(price):
    return 'budget' if price < 20 else 'mid' if price <= 60 else 'luxury'


def main(src):
    rows, seen, skipped = [], set(), {'not a face-routine product': 0, 'no ingredient list': 0, 'duplicate': 0}
    with open(src, encoding='utf-8') as fh:
        for i, r in enumerate(csv.DictReader(fh)):
            if r['primary_category'] != 'Skincare' or r['tertiary_category'] not in TYPE:
                skipped['not a face-routine product'] += 1
                continue
            ings = parse_ingredients(r['ingredients'])
            if not ings:
                skipped['no ingredient list'] += 1
                continue
            key = (r['brand_name'].lower().strip(), r['product_name'].lower().strip())
            if key in seen:
                skipped['duplicate'] += 1
                continue
            seen.add(key)
            ptype, step = TYPE[r['tertiary_category']]
            hl = highlights(r['highlights'])
            low = ' | '.join(i.lower() for i in ings)

            concerns, tags, keys = set(), [], []
            for h in hl:
                if h.startswith('Good for: '):
                    c = GOOD_FOR.get(h[len('Good for: '):])
                    if c:
                        concerns.add(c)
            for pat, display, tag, supports in KEY:
                if re.search(pat, low) and tag not in tags:
                    tags.append(tag); keys.append(display)
                    if tag in TARGETED:          # only ingredients that really target a concern add it
                        concerns.update(supports)
            if ptype == 'Eye Care' and any(t in tags for t in ('caffeine', 'vitamin c', 'niacinamide')):
                concerns.add('dark circles')
            if ptype != 'Eye Care':
                concerns.discard('dark circles')

            skin = []
            for h in hl:
                m = re.match(r'Best for (.+?) Skin', h)
                if m:
                    skin += [SKIN[s.strip()] for s in m.group(1).split(',') if s.strip() in SKIN]

            a = rc.analyze(ings)
            strong = bool(a['actives'] & {'retinoid', 'aha', 'bha', 'lactic', 'bp'})
            price = float(r['price_usd'] or 0)
            rows.append({
                'id': 20000 + i,
                'sephora_id': r['product_id'].strip(),
                # minis, jumbo/limited editions, sets, refills and out-of-stock items are often gone from
                # Sephora now, so they are kept out of the shop and recommendations
                'retired': bool(RETIRE.search(r['product_name']) or r.get('limited_edition') == '1' or r.get('out_of_stock') == '1'),
                'name': r['product_name'].strip(),
                'brand': r['brand_name'].strip(),
                'type': ptype, 'step': step,
                'price': price, 'price_tier': tier(price),
                'skin_types': sorted(set(skin)),
                'concerns': sorted(concerns),
                'key_ingredients': keys[:4],
                'ingredients': tags,
                'ingredients_full': ings,
                'description': ', '.join(h for h in hl if not h.startswith(('Good for', 'Best for')))[:160],
                'fragrance_free': 'Fragrance Free' in hl or not a['fragrance'],
                'alcohol_free': not a['drying_alcohol'],
                'am': ptype != 'Mask' and not ('retinoid' in a['actives']),
                'pm': ptype != 'SPF',
                'strong_actives': strong,
                'rating': round(float(r['rating']), 2) if r['rating'] else None,
                'reviews': int(float(r['reviews'])) if r['reviews'] else 0,
                'source': 'sephora2023',
            })
    with open(OUT, 'w') as fh:
        json.dump(rows, fh)
    print(f'wrote {len(rows)} products to {OUT}')
    for k, v in skipped.items():
        print(f'  skipped ({k}): {v}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'raw', 'product_info.csv'))
