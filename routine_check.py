"""Check a user's current routine: clashes between products, doubling up on
strong actives, ingredients commonly reported to clog pores, and skin-type fit.

Works on full ingredient lists (Sephora dataset, or a list the user pastes in)
and on the key-ingredient tags of the curated/Kaggle catalog.

Caveat shown to users: pore-clogging ("comedogenic") ratings come mostly from
older rabbit-ear tests and depend on concentration, so a flag means "watch for
breakouts", not "this will break you out".
"""
import re

# ── Active ingredient detection ──────────────────────────────────────────────
# Each maps to the canonical ingredient names used by CONFLICT_RULES in app.py.
# Retinyl palmitate is left out on purpose: it's a very weak form of vitamin A found
# in many CC creams and sunscreens, and counting it caused false retinol clashes.
ACTIVES = {
    'retinoid': (r'\bretin(ol|al|aldehyde|oic acid)\b|retinyl propionate|tretinoin|adapalene|hydroxypinacolone retinoate|granactive retinoid', 'retinol'),
    'aha':      (r'\b(glycolic|mandelic) acid\b|alpha[- ]hydroxy', 'glycolic acid'),
    'lactic':   (r'\blactic acid\b', 'lactic acid'),          # only counted near the top of the list (see below)
    'bha':      (r'\bsalicylic acid\b|betaine salicylate', 'salicylic acid'),
    'vitamin_c': (r'\bascorbic acid\b|ascorbyl glucoside|ethyl ascorbic|tetrahexyldecyl ascorbate|(sodium|magnesium) ascorbyl phosphate', 'vitamin c'),
    'pure_c':   (r'\bl?-?ascorbic acid\b', 'ascorbic acid'),
    'bp':       (r'benzoyl peroxide', 'benzoyl peroxide'),
    'niacinamide': (r'\bniacinamide\b', 'niacinamide'),
}
ACTIVE_LABELS = {'retinoid': 'vitamin A (retinol)', 'aha': 'an exfoliating acid (AHA)', 'lactic': 'an exfoliating acid (AHA)',
                 'bha': 'an exfoliating acid (BHA)', 'vitamin_c': 'vitamin C', 'pure_c': 'vitamin C',
                 'bp': 'benzoyl peroxide', 'niacinamide': 'niacinamide'}

# ── Commonly cited pore-clogging ingredients (comedogenic rating 4–5) ───────
PORE_CLOGGING = {
    'coconut oil': r'cocos nucifera.*oil|coconut oil',
    'cocoa butter': r'theobroma cacao.*butter|cocoa butter',
    'isopropyl myristate': r'isopropyl myristate',
    'isopropyl palmitate': r'isopropyl palmitate',
    'isopropyl isostearate': r'isopropyl isostearate',
    'myristyl myristate': r'myristyl myristate',
    'myristyl lactate': r'myristyl lactate',
    'laureth-4': r'laureth-4\b',
    'oleth-3': r'oleth-3\b',
    'wheat germ oil': r'triticum vulgare.*germ oil|wheat germ oil',
    'acetylated lanolin': r'acetylated lanolin',
    'ethylhexyl palmitate': r'ethylhexyl palmitate|octyl palmitate',
    'decyl oleate': r'decyl oleate',
    'isocetyl stearate': r'isocetyl stearate',
    'butyl stearate': r'butyl stearate',
    'linseed oil': r'linum usitatissimum.*oil|linseed oil',
    'sodium lauryl sulfate': r'sodium lauryl sulfate',
}

# ── Common irritants for sensitive or dry skin ──────────────────────────────
FRAGRANCE = r'^(fragrance|parfum|perfume|aroma)\b|\bfragrance\b|\bparfum\b'
ESSENTIAL_OILS = (r'\b(lavandula|lavender|citrus|bergamot|eucalyptus|peppermint|mentha|rosmarinus|rosemary|'
                  r'melaleuca|tea tree|ylang|clove|cinnamomum|cinnamon|geranium|lemongrass)\b.*oil'
                  r'|\blimonene\b|\blinalool\b|\bcitral\b|\bgeraniol\b|\beugenol\b')
DRYING_ALCOHOL = r'alcohol denat|\bsd alcohol|denatured alcohol|^alcohol$'


def split_inci(text):
    """Split a pasted ingredient list on commas outside parentheses."""
    text = re.sub(r'(?i)^\s*ingredients?\s*[:\-]\s*', '', text or '')
    out, depth, cur = [], 0, ''
    for ch in text.replace('\n', ','):
        depth += ch in '(['
        depth -= ch in ')]'
        if ch == ',' and depth <= 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return [re.sub(r'\s+', ' ', i).strip(' .*') for i in out if i.strip(' .*')]


def analyze(ingredients):
    """Return detected actives, pore-clogging and irritant ingredients for one list."""
    low = [i.lower() for i in ingredients]
    n = max(1, len(low))
    actives = set()
    for key, (pat, _) in ACTIVES.items():
        for pos, ing in enumerate(low):
            if re.search(pat, ing):
                # polymers like "lactic acid/glycolic acid copolymer" aren't exfoliants
                if 'polymer' in ing:
                    continue
                # lactic acid low in a long list is usually just a pH adjuster
                if key == 'lactic' and n > 8 and pos > n * 0.5:
                    continue
                # vitamin C near the end of a long list is usually a tiny-dose antioxidant
                if key in ('vitamin_c', 'pure_c') and n > 10 and pos > n * 0.6:
                    continue
                actives.add(key)
                break
    clog = [name for name, pat in PORE_CLOGGING.items() if any(re.search(pat, i) for i in low)]
    return {
        'actives': actives,
        'pore_clogging': clog,
        'fragrance': any(re.search(FRAGRANCE, i) for i in low),
        'essential_oils': sorted({m.group(0) for i in low for m in [re.search(ESSENTIAL_OILS, i)] if m})[:3],
        'drying_alcohol': any(re.search(DRYING_ALCOHOL, i) for i in low),
    }


def canonical(actives):
    return {ACTIVES[a][1] for a in actives}


def check_routine(items, conflict_rules, current_actives=(), current_labels=None,
                  skin_types=(), breakout_prone=False):
    """items: list of {name, brand, ingredients (list), skin_types (list), partial (bool)}"""
    skin_types = [s for s in skin_types if s]
    sensitive = 'sensitive' in skin_types
    dry = 'dry' in skin_types
    oily_ish = breakout_prone or bool({'oily', 'combination'} & set(skin_types))

    reports, ing_owner = [], {}
    for it in items:
        a = analyze(it['ingredients'])
        for ing in canonical(a['actives']):
            ing_owner.setdefault(ing, []).append(it['name'])
        flags = []
        # skin-type fit
        labels = it.get('skin_types') or []
        if skin_types:
            if 'all' in labels or any(s in labels for s in skin_types):
                flags.append({'level': 'ok', 'text': 'Made for ' + ' and '.join(s for s in skin_types if s in labels or 'all' in labels) + ' skin.'})
            elif labels:
                flags.append({'level': 'warn', 'text': f"Labeled for {', '.join(labels)} skin, not {' or '.join(skin_types)}."})
            elif it.get('custom'):
                flags.append({'level': 'info', 'text': 'We can\'t check skin-type labels for products you paste in.'})
            else:
                flags.append({'level': 'info', 'text': 'The seller doesn\'t say which skin types this is for.'})
        # breakouts
        if a['pore_clogging']:
            level = 'warn' if oily_ish else 'info'
            names = a['pore_clogging'][:3]
            listed = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
            flags.append({'level': level, 'text': 'Contains ' + listed +
                          ', which can clog pores' + (' in breakout-prone skin.' if level == 'warn' else ' for some people.')})
        # irritants
        if sensitive and a['fragrance']:
            flags.append({'level': 'warn', 'text': 'Contains fragrance, a common trigger for sensitive skin.'})
        if sensitive and a['essential_oils']:
            flags.append({'level': 'warn', 'text': 'Contains essential oils or their scent compounds (' + ', '.join(a['essential_oils']) + '), which can irritate sensitive skin.'})
        if (sensitive or dry) and a['drying_alcohol']:
            flags.append({'level': 'warn', 'text': 'Contains drying alcohol (alcohol denat.), which can leave dry or sensitive skin tight.'})
        if it.get('partial'):
            flags.append({'level': 'info', 'text': 'We only have this product\'s key ingredients, so the breakout and irritant checks may miss things.'})
        reports.append({'name': it['name'], 'brand': it.get('brand', ''),
                        'actives': sorted({ACTIVE_LABELS[x] for x in a['actives']}), 'flags': flags})

    # actives the user said they use (from chips), without a specific product
    for key in current_actives:
        for ing in key_ingredients(key):
            ing_owner.setdefault(ing, []).append(current_labels.get(key, key) if current_labels else key)

    conflicts = []
    for rule in conflict_rules:
        a_hits = sorted({p for ing in rule['group_a'] if ing in ing_owner for p in ing_owner[ing]})
        b_hits = sorted({p for ing in rule['group_b'] if ing in ing_owner for p in ing_owner[ing]})
        # only a clash between two different products (a single product formulated
        # with both was designed that way)
        if any(pa != pb for pa in a_hits for pb in b_hits):
            conflicts.append({'severity': rule['severity'], 'name_a': rule.get('name_a', ''), 'name_b': rule.get('name_b', ''),
                              'message': rule['message'], 'tip': rule['tip'], 'products_a': a_hits, 'products_b': b_hits})

    # doubling up on the strongest actives
    retinoid_products = sorted(set(ing_owner.get('retinol', [])))
    acid_products = sorted({p for ing in ('glycolic acid', 'lactic acid', 'salicylic acid') for p in ing_owner.get(ing, [])})
    if len(retinoid_products) >= 2:
        conflicts.append({'severity': 'medium', 'name_a': 'vitamin A (retinol)', 'name_b': 'more vitamin A',
                          'message': 'More than one product has vitamin A (retinol). Stacking them raises the chance of peeling and irritation without much extra benefit.',
                          'tip': 'Pick one vitamin A product and use it at night.',
                          'products_a': retinoid_products[:1], 'products_b': retinoid_products[1:]})
    if len(acid_products) >= 3 or (len(acid_products) >= 2 and (sensitive or dry)):
        conflicts.append({'severity': 'medium', 'name_a': 'exfoliating acids', 'name_b': 'more exfoliating acids',
                          'message': 'Several products exfoliate. Using them all every day can over-exfoliate, leaving skin red, tight or stinging.',
                          'tip': 'Keep one exfoliating product, or use them on different days.',
                          'products_a': acid_products[:1], 'products_b': acid_products[1:]})

    order = {'high': 0, 'medium': 1, 'low': 2}
    conflicts.sort(key=lambda c: order.get(c['severity'], 3))
    return {
        'conflicts': conflicts,
        'products': reports,
        'summary': {
            'clashes': len(conflicts),
            'breakout_flags': sum(1 for r in reports for f in r['flags'] if 'clog pores' in f['text']),
            'fit_issues': sum(1 for r in reports for f in r['flags'] if f['level'] == 'warn' and 'clog pores' not in f['text']),
        },
    }


_CURRENT = {
    'retinol': ['retinol'], 'vitamin_c': ['vitamin c'], 'aha_bha': ['glycolic acid', 'salicylic acid'],
    'benzoyl_peroxide': ['benzoyl peroxide'],
}


def key_ingredients(key):
    return _CURRENT.get(key, [])
