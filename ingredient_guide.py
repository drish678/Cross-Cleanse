"""Ingredients page: how often common ingredients appear on real labels, in plain words,
with links to dermatologist-written sources for the active ingredients.

Counts come from the full ingredient lists in the Sephora 2023 dataset (every product
there has a complete label), so the percentages describe what is actually on shelves.
"""
import re

# Sources: written or reviewed by dermatologists (AAD, DermNet) or a hospital health library.
AAD = 'American Academy of Dermatology'
DERMNET = 'DermNet'
CLEVELAND = 'Cleveland Clinic'

# Everyday "building block" ingredients. Most labels are mostly these.
COMMON = [
    {'name': 'Glycerin', 'match': [r'\bglycerin\b'], 'role': 'Hydrator',
     'what': 'Pulls water into the top layer of skin. One of the oldest, gentlest moisturizing ingredients.'},
    {'name': 'Water', 'match': [r'\bwater\b', r'\baqua\b'], 'role': 'Base',
     'what': 'The base most creams, gels and serums are built on. Listed first when it is the largest part.'},
    {'name': 'Phenoxyethanol', 'match': [r'\bphenoxyethanol\b'], 'role': 'Preservative',
     'what': 'Stops bacteria and mold growing in the product once it is open.'},
    {'name': 'Butylene glycol', 'match': [r'\bbutylene glycol\b'], 'role': 'Hydrator',
     'what': 'Holds water and helps other ingredients spread and dissolve.'},
    {'name': 'Vitamin E (tocopherol)', 'match': [r'\btocopherol\b', r'\btocopheryl acetate\b'], 'role': 'Antioxidant',
     'what': 'Protects the oils in the formula from going off, and adds a little antioxidant help for skin.'},
    {'name': 'Hyaluronic acid', 'match': [r'\bsodium hyaluronate\b', r'\bhyaluronic acid\b'], 'role': 'Hydrator',
     'what': 'Holds many times its weight in water, so skin looks plumper and feels less tight.'},
    {'name': 'Citric acid', 'match': [r'\bcitric acid\b'], 'role': 'pH adjuster',
     'what': 'Usually a tiny amount to set the pH. It is not there to exfoliate.'},
    {'name': 'Ethylhexylglycerin', 'match': [r'\bethylhexylglycerin\b'], 'role': 'Preservative helper',
     'what': 'Helps preservatives work at lower amounts and softens the feel of the formula.'},
    {'name': 'Xanthan gum', 'match': [r'\bxanthan gum\b'], 'role': 'Thickener',
     'what': 'A plant-based gum that gives gels and lotions their texture.'},
    {'name': 'Propanediol', 'match': [r'\bpropanediol\b'], 'role': 'Hydrator',
     'what': 'A light, often plant-derived solvent that also holds water.'},
    {'name': 'Caprylyl glycol', 'match': [r'\bcaprylyl glycol\b'], 'role': 'Preservative helper',
     'what': 'Moisturizes and helps keep the product free of microbes.'},
    {'name': 'Squalane', 'match': [r'\bsqualane\b'], 'role': 'Emollient',
     'what': 'A light, stable oil similar to one your skin makes. Softens without feeling greasy.'},
    {'name': 'Caprylic/capric triglyceride', 'match': [r'\bcaprylic/capric triglyceride\b'], 'role': 'Emollient',
     'what': 'A light oil made from coconut or palm fats that smooths and softens.'},
    {'name': 'Dimethicone', 'match': [r'\bdimethicone\b'], 'role': 'Emollient',
     'what': 'A silicone that gives a smooth, silky finish and helps slow water loss.'},
    {'name': '1,2-Hexanediol', 'match': [r'\b1\s*,\s*2-hexanediol\b'], 'role': 'Preservative helper',
     'what': 'Holds water and supports the preservative system.'},
    {'name': 'Sodium benzoate and potassium sorbate', 'match': [r'\bsodium benzoate\b', r'\bpotassium sorbate\b'], 'role': 'Preservative',
     'what': 'Food-grade preservatives that keep the product safe to use.'},
    {'name': 'Disodium EDTA', 'match': [r'\bdisodium edta\b'], 'role': 'Stabilizer',
     'what': 'Binds minerals in water so the formula stays stable and the preservative works.'},
    {'name': 'Carbomer', 'match': [r'\bcarbomer\b'], 'role': 'Thickener',
     'what': 'Turns liquids into clear gels.'},
    {'name': 'Cetearyl alcohol', 'match': [r'\bcetearyl alcohol\b', r'\bcetyl alcohol\b'], 'role': 'Emollient',
     'what': 'A waxy "fatty alcohol" that thickens creams. It is not drying like the alcohol in toners.'},
    {'name': 'Panthenol (vitamin B5)', 'match': [r'\bpanthenol\b'], 'role': 'Soother',
     'what': 'Soothes and helps skin hold on to moisture.'},
    {'name': 'Limonene and linalool', 'match': [r'\blimonene\b', r'\blinalool\b'], 'role': 'Fragrance',
     'what': 'Scent chemicals found in citrus and lavender oils. A common cause of fragrance allergy.',
     'link': 'https://dermnetnz.org/topics/fragrance-allergy', 'source': DERMNET},
    {'name': 'Fragrance (parfum)', 'match': [r'\bfragrance\b', r'\bparfum\b'], 'role': 'Fragrance',
     'what': 'A blend that can hold many scent chemicals. Worth skipping if your skin reacts easily.',
     'link': 'https://dermnetnz.org/topics/fragrance-allergy', 'source': DERMNET},
]

# Ingredients that do a specific job for skin. Each links to a dermatologist source.
ACTIVES = [
    {'name': 'Niacinamide (vitamin B3)', 'match': [r'\bniacinamide\b', r'\bnicotinamide\b'],
     'what': 'Calms redness, helps with oil and the look of pores, and supports the skin barrier. Gentle enough for most skin.',
     'link': 'https://dermnetnz.org/topics/nicotinamide', 'source': DERMNET},
    {'name': 'Hyaluronic acid', 'match': [r'\bsodium hyaluronate\b', r'\bhyaluronic acid\b'],
     'what': 'Draws water into the skin to keep it hydrated and plump. Works best on damp skin under a moisturizer.',
     'link': 'https://my.clevelandclinic.org/health/articles/22915-hyaluronic-acid', 'source': CLEVELAND},
    {'name': 'Ceramides', 'match': [r'\bceramide'],
     'what': 'Fats your skin already makes. Added ceramides help rebuild the barrier so skin holds moisture.',
     'link': 'https://health.clevelandclinic.org/ceramides', 'source': CLEVELAND},
    {'name': 'Vitamin C', 'match': [r'\bascorbic acid\b', r'\bascorbyl\b', r'\bascorbate\b'],
     'what': 'An antioxidant that helps with dullness and dark spots. Many forms are unstable, so packaging matters.',
     'link': 'https://dermnetnz.org/topics/topical-vitamin-c', 'source': DERMNET},
    {'name': 'Retinol and retinoids', 'match': [r'\bretinol\b', r'\bretinal\b', r'\bretinaldehyde\b', r'\bhydroxypinacolone retinoate\b'],
     'what': 'Vitamin A forms that speed up skin renewal, for fine lines, texture and breakouts. Start slowly, use at night.',
     'link': 'https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/retinoid-retinol', 'source': AAD},
    {'name': 'Glycolic and lactic acid (AHAs)', 'match': [r'\bglycolic acid\b', r'\blactic acid\b', r'\bmandelic acid\b'],
     'what': 'Exfoliating acids that loosen dead skin for smoother texture and a more even tone. Can make skin sun-sensitive.',
     'link': 'https://dermnetnz.org/topics/alpha-hydroxy-acid-facial-treatments', 'source': DERMNET},
    {'name': 'Salicylic acid (BHA)', 'match': [r'\bsalicylic acid\b'],
     'what': 'An oil-soluble exfoliant that gets into pores, so it suits blackheads and breakouts. Can be drying.',
     'link': 'https://my.clevelandclinic.org/health/drugs/20341-salicylic-acid-topical-gel-cream-lotion-solution', 'source': CLEVELAND},
    {'name': 'Azelaic acid', 'match': [r'\bazelaic acid\b'],
     'what': 'Helps with breakouts, redness and dark marks, and is usually gentler than other acids.',
     'link': 'https://dermnetnz.org/topics/azelaic-acid', 'source': DERMNET},
    {'name': 'Zinc oxide and titanium dioxide', 'match': [r'\bzinc oxide\b', r'\btitanium dioxide\b'],
     'what': 'Mineral sunscreen filters. Dermatologists often suggest them for sensitive skin.',
     'link': 'https://www.aad.org/public/everyday-care/sun-protection/sunscreen/understand-sunscreen-labels', 'source': AAD},
]

# General reading from dermatologists.
FURTHER = [
    {'title': 'Face washing 101', 'source': AAD,
     'link': 'https://www.aad.org/public/skin-hair-nails/skin-care/face-washing-101'},
    {'title': 'How to get the most from skin care products (and how to patch test)', 'source': AAD,
     'link': 'https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/maximize-anti-aging-products'},
    {'title': 'How to select anti-aging skin care products', 'source': AAD,
     'link': 'https://www.aad.org/public/skin-hair-nails/anti-aging-skin-care/selecting-anti-aging-products'},
    {'title': 'Skin care tips dermatologists use', 'source': AAD,
     'link': 'https://www.aad.org/public/everyday-care/skin-care-basics/care/skin-care-tips-dermatologists-use'},
    {'title': 'How to decode sunscreen labels', 'source': AAD,
     'link': 'https://www.aad.org/public/everyday-care/sun-protection/sunscreen/understand-sunscreen-labels'},
]


def build(products):
    """Count how many full labels contain each ingredient group."""
    labels = []
    for p in products:
        full = p.get('ingredients_full')
        if full:
            labels.append(', '.join(full).lower())
    total = len(labels)

    def count(patterns):
        rx = [re.compile(x) for x in patterns]
        return sum(1 for lab in labels if any(r.search(lab) for r in rx))

    def pack(item):
        n = count(item['match'])
        out = {k: v for k, v in item.items() if k != 'match'}
        out['count'] = n
        out['pct'] = round(100 * n / total) if total else 0
        return out

    common = sorted((pack(i) for i in COMMON), key=lambda x: -x['count'])
    actives = sorted((pack(i) for i in ACTIVES), key=lambda x: -x['count'])
    return {'total': total, 'common': common, 'actives': actives, 'further': FURTHER}
