"""Convert the Sephora "Cosmetics Datasets" (1,472 products with full ingredient
lists and skin-type labels) into data/sephora_products.json for the routine checker.

Source: Kaggle, "Cosmetics datasets" by kingabzpro (originally a DataCamp project).
Put cosmetics.csv in data/raw/ and run:  python scripts/import_sephora.py
"""
import csv, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'raw', 'cosmetics.csv')
OUT = os.path.join(ROOT, 'data', 'sephora_products.json')

TYPE = {'Moisturizer': 'Moisturiser', 'Cleanser': 'Cleanser', 'Face Mask': 'Mask',
        'Treatment': 'Serum', 'Eye cream': 'Eye Care', 'Sun protect': 'SPF'}
SKIN = ['Combination', 'Dry', 'Normal', 'Oily', 'Sensitive']


def split_inci(text):
    """Split an ingredient list on commas that aren't inside parentheses."""
    out, depth, cur = [], 0, ''
    for ch in text:
        depth += ch in '([' ; depth -= ch in ')]'
        if ch == ',' and depth <= 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return [re.sub(r'\s+', ' ', i).strip(' .*') for i in out if i.strip(' .*')]


def main():
    rows, skipped = [], 0
    with open(SRC, encoding='utf-8-sig') as fh:
        for i, r in enumerate(csv.DictReader(fh)):
            ing = r['Ingredients'].strip()
            if len(ing) < 30 or ing.lower().startswith(('visit the', 'no info', '#name')):
                skipped += 1
                continue
            labels = [s.lower() for s in SKIN if r[s].strip() == '1']
            rows.append({
                'id': 5000 + i,
                'name': r['Name'].strip(),
                'brand': r['Brand'].strip().title() if r['Brand'].isupper() else r['Brand'].strip(),
                'type': TYPE.get(r['Label'], r['Label']),
                'price': float(r['Price'] or 0),
                'skin_types': labels,              # empty = not labeled by the retailer
                'ingredients_full': split_inci(ing),
                'source': 'sephora',
            })
    with open(OUT, 'w') as fh:
        json.dump(rows, fh)
    print(f'wrote {len(rows)} products, skipped {skipped} without a real ingredient list')


if __name__ == '__main__':
    main()
