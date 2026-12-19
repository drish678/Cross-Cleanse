from flask import Flask, render_template, request, jsonify
import json
import numpy as np
import os
import re
import datetime
from urllib.parse import quote_plus

EVENTS_PATH = os.environ.get('EVENTS_PATH', os.path.join(os.path.dirname(__file__), 'data', 'events.jsonl'))

DATABASE_URL = os.environ.get('DATABASE_URL')

app = Flask(__name__)


# ── Event storage ─────────────────────────────────────────────
# With DATABASE_URL set (e.g. a free Neon or Supabase Postgres), events are
# saved to the `events` table. Without it, they go to a local file, which
# Render wipes on restart.
_db_ready = False


def _db_connect():
    import psycopg
    return psycopg.connect(DATABASE_URL, connect_timeout=5)


def _ensure_table():
    global _db_ready
    if _db_ready:
        return
    with _db_connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id      BIGSERIAL PRIMARY KEY,
                ts      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                event   TEXT        NOT NULL,
                session TEXT,
                value   TEXT
            )""")
    _db_ready = True


def save_event(record, line):
    if DATABASE_URL:
        try:
            _ensure_table()
            with _db_connect() as conn:
                conn.execute(
                    "INSERT INTO events (ts, event, session, value) VALUES (%s, %s, %s, %s)",
                    (record['ts'], record['event'], record['session'],
                     None if record['value'] is None else str(record['value'])))
            return
        except Exception as exc:  # never let tracking break the site
            print(f'EVENT_DB_ERROR {exc}', flush=True)
    try:
        with open(EVENTS_PATH, 'a') as fh:
            fh.write(line + '\n')
    except OSError:
        pass

def load_products():
    base_path = os.path.dirname(__file__)
    with open(os.path.join(base_path, 'data', 'products.json')) as f:
        curated = json.load(f)
    catalog_path = os.path.join(base_path, 'data', 'products_catalog.json')
    catalog = json.load(open(catalog_path)) if os.path.exists(catalog_path) else []
    sephora_path = os.path.join(base_path, 'data', 'sephora_2023.json')
    sephora = json.load(open(sephora_path)) if os.path.exists(sephora_path) else []
    sephora = [p for p in sephora if not p.get('retired')]     # minis, limited editions, sets, out of stock
    products = curated + catalog + sephora
    strong = {'retinol', 'retinal', 'glycolic acid', 'lactic acid', 'salicylic acid', 'mandelic acid', 'benzoyl peroxide'}
    for p in products:
        clean_active_tags(p)
        p.setdefault('strong_actives', bool(strong & {i.lower() for i in p.get('ingredients', [])}))
        p['shop_url'], p['shop_label'], p['amazon_url'] = shop_link(p)
        p['sephora_search'] = sephora_search(p) if p.get('sephora_id') else None
    return products


def shop_link(p):
    """Where to send people to buy a product. Cross Cleanse doesn't sell anything.

    Products from the Sephora dataset link to their exact Sephora page (the dataset
    includes Sephora's product id, and sephora.com/product/<id> opens that product).
    Amazon gives out exact product ids only through its affiliate API, so every
    product also gets an Amazon search for its exact brand and name, which testers
    asked for in usability round 1. No affiliate tag is used."""
    name, brand = p.get('name', ''), p.get('brand', '')
    query = name if name.lower().startswith(brand.lower()) else f"{brand} {name}".strip()
    amazon = 'https://www.amazon.com/s?k=' + quote_plus(query)
    pid = p.get('sephora_id')
    if pid:
        return f'https://www.sephora.com/product/{pid}', 'View at Sephora', amazon
    return amazon, 'Search on Amazon', None


def sephora_search(p):
    """Fallback when a product from the 2023 data is no longer on Sephora: their own search."""
    name, brand = p.get('name', ''), p.get('brand', '')
    return 'https://www.sephora.com/search?keyword=' + quote_plus(f"{brand} {name}".strip())


# Active ingredients that the conflict rules depend on. The Kaggle catalog's
# tags were not generated from real ingredient lists (see scripts/clean_data.py),
# so an active tag is kept only if the product description mentions it.
ACTIVE_EVIDENCE = {
    'retinol': ['retinol', 'retinal', 'retinoid', 'vitamin a'],
    'retinal': ['retinal', 'retinaldehyde'],
    'retinoic acid': ['retinoic'],
    'salicylic acid': ['salicylic', 'bha', 'beta hydroxy'],
    'glycolic acid': ['glycolic'],
    'lactic acid': ['lactic'],
    'mandelic acid': ['mandelic'],
    'aha': ['aha', 'alpha hydroxy', 'glycolic', 'lactic', 'mandelic'],
    'bha': ['bha', 'beta hydroxy', 'salicylic'],
    'vitamin c': ['vitamin c', 'ascorbic', 'ascorbyl'],
    'ascorbic acid': ['ascorbic'],
    'benzoyl peroxide': ['benzoyl'],
}


def clean_active_tags(p):
    if p.get('source') != 'catalog':
        return 0
    desc = ((p.get('name') or '') + ' ' + (p.get('description') or '')).lower()
    dropped = [ing for ing in p['ingredients']
               if ing in ACTIVE_EVIDENCE and not any(w in desc for w in ACTIVE_EVIDENCE[ing])]
    if dropped:
        p['ingredients'] = [i for i in p['ingredients'] if i not in dropped]
        p['key_ingredients'] = [k for k in p.get('key_ingredients', []) if k.lower() not in dropped]
    return len(dropped)


PRODUCTS = load_products()
import ingredient_guide
# Changes whenever app.js or style.css change, so browsers fetch the new files instead of an old cached copy
ASSET_VERSION = str(int(max(os.path.getmtime(os.path.join(os.path.dirname(__file__), 'static', f))
                            for f in ('js/app.js', 'css/style.css'))))
import external_products
INGREDIENT_GUIDE = ingredient_guide.build(PRODUCTS)

# Products that can be looked up in the routine checker: the recommendation
# catalog (key-ingredient tags only) plus the Sephora dataset (full ingredient lists).
import routine_check
_seph_path = os.path.join(os.path.dirname(__file__), 'data', 'sephora_products.json')
SEPHORA = json.load(open(_seph_path)) if os.path.exists(_seph_path) else []
for _p in SEPHORA:
    _p['shop_url'], _p['shop_label'], _p['amazon_url'] = shop_link(_p)
_seen = {(p['brand'].lower(), p['name'].lower()) for p in PRODUCTS}
SEPHORA = [p for p in SEPHORA if (p['brand'].lower(), p['name'].lower()) not in _seen]
LOOKUP = {p['id']: p for p in PRODUCTS + SEPHORA}
_SEARCH_INDEX = [(p['id'], (p['brand'] + ' ' + p['name']).lower()) for p in PRODUCTS + SEPHORA]

# Known ingredient conflicts
CONFLICT_RULES = [
    {
        "group_a": ["retinol", "retinoic acid", "tretinoin", "retinaldehyde", "retinyl propionate", "hydroxypinacolone retinoate"],
        "group_b": ["glycolic acid", "lactic acid", "mandelic acid", "salicylic acid", "betaine salicylate", "alpha hydroxy acid", "aha", "bha", "gluconolactone", "lactobionic acid"],
        "severity": "high",
        "name_a": "vitamin A (retinol)", "name_b": "exfoliating acids (AHA/BHA)",
        "message": "Using vitamin A (retinol) and exfoliating acids (AHA/BHA) together can over-exfoliate, leaving skin red, dry and irritated.",
        "tip": "Use them on different nights: acids one night, retinol the next."
    },
    {
        "group_a": ["retinol", "retinoic acid", "tretinoin", "retinaldehyde", "retinyl propionate"],
        "group_b": ["ascorbic acid", "vitamin c", "3-o-ethyl ascorbic acid", "ascorbyl glucoside"],
        "severity": "medium",
        "name_a": "vitamin A (retinol)", "name_b": "vitamin C",
        "message": "Vitamin A (retinol) and vitamin C at the same time can irritate skin and make each other less effective.",
        "tip": "Use vitamin C in the morning and retinol at night."
    },
    {
        "group_a": ["benzoyl peroxide"],
        "group_b": ["retinol", "retinoic acid", "ascorbic acid", "vitamin c"],
        "severity": "high",
        "name_a": "benzoyl peroxide (an acne treatment)", "name_b": "retinol or vitamin C",
        "message": "Benzoyl peroxide breaks down retinol and vitamin C, so they stop working.",
        "tip": "Use benzoyl peroxide in the morning and retinol or vitamin C at night, or on different days."
    },
    {
        "group_a": ["niacinamide"],
        "group_b": ["ascorbic acid"],
        "severity": "low",
        "name_a": "niacinamide", "name_b": "pure vitamin C (ascorbic acid)",
        "message": "Pure vitamin C and niacinamide can make some people's skin flush.",
        "tip": "Consider using them at different times, or choose a Vitamin C derivative like ascorbyl glucoside which is stable with niacinamide."
    }
]


# Quiz answers for "current actives" -> ingredient names used in CONFLICT_RULES
CURRENT_ACTIVES = {
    "retinol":          {"label": "Your current retinoid",          "ingredients": ["retinol"]},
    "vitamin_c":        {"label": "Your current vitamin C",         "ingredients": ["vitamin c"]},
    "aha_bha":          {"label": "Your current AHA/BHA",           "ingredients": ["aha", "bha"]},
    "benzoyl_peroxide": {"label": "Your current benzoyl peroxide",  "ingredients": ["benzoyl peroxide"]},
}


# Plain-language notes on what common ingredients do (usability finding 2:
# testers could repeat "picked for dryness" but not what the ingredients do).
# General cosmetic descriptions, not medical claims.
INGREDIENT_INFO = {
    'hyaluronic acid': 'draws water into the skin to keep it hydrated and plump',
    'sodium hyaluronate': 'a form of hyaluronic acid that holds water in the skin',
    'ceramides': 'help rebuild the skin barrier so it holds moisture',
    'niacinamide': 'vitamin B3; helps calm redness, even tone and refine pores',
    'centella asiatica': 'a soothing plant extract (cica) that calms irritated skin',
    'madecassoside': 'a soothing compound from centella that calms redness',
    'green tea': 'an antioxidant that soothes and protects skin',
    'collagen': 'a moisturizing protein that helps skin feel smoother',
    'peptides': 'small proteins that support firmer-looking skin',
    'adenosine': 'helps smooth the look of fine lines',
    'vitamin c': 'an antioxidant that brightens dull skin and fades dark spots',
    'ascorbic acid': 'pure vitamin C; brightens and fades dark spots',
    'vitamin e': 'an antioxidant that moisturizes and protects skin',
    'ferulic acid': 'an antioxidant that boosts vitamin C',
    'tea tree': 'a plant oil that helps calm breakouts',
    'salicylic acid': 'a BHA exfoliant that clears inside pores and helps with breakouts',
    'bha': 'an exfoliating acid (like salicylic acid) that clears pores',
    'aha': 'exfoliating acids (like glycolic acid) that smooth and brighten the surface',
    'glycolic acid': 'an AHA exfoliant that smooths texture and brightens',
    'lactic acid': 'a gentle AHA exfoliant that also hydrates',
    'mandelic acid': 'a gentle AHA exfoliant for sensitive skin',
    'retinol': 'vitamin A; speeds up skin renewal to smooth lines and fade spots',
    'retinal': 'a faster-acting form of vitamin A (retinol)',
    'retinyl propionate': 'a gentle form of vitamin A (retinol)',
    'bakuchiol': 'a plant alternative to retinol that is gentler on skin',
    'squalane': 'a light oil that moisturizes without feeling greasy',
    'glycerin': 'a basic moisturizer that draws water into skin',
    'rice extract': 'helps brighten and soften skin',
    'mugwort': 'a soothing plant extract for irritated skin',
    'kaolin clay': 'absorbs excess oil and cleans out pores',
    'charcoal': 'absorbs oil and dirt from pores',
    'activated charcoal': 'absorbs oil and dirt from pores',
    'beta-glucan': 'soothes and hydrates sensitive skin',
    'witch hazel': 'a plant extract that tightens the look of pores',
    'snail mucin': 'hydrates and helps skin look smoother',
    'snail secretion filtrate': 'hydrates and helps skin look smoother',
    'zinc': 'helps control oil and calm breakouts',
    'zinc pca': 'helps control oil and calm breakouts',
    'zinc oxide': 'a mineral sunscreen that blocks UV rays',
    'aloe vera': 'cools and soothes skin',
    'allantoin': 'soothes and softens skin',
    'propolis': 'a bee-made ingredient that soothes and hydrates',
    'bifida ferment': 'a probiotic ferment that supports the skin barrier',
    'shea butter': 'a rich butter that softens dry skin',
    'vitamin b5': 'panthenol; soothes and hydrates',
    'panthenol': 'vitamin B5; soothes and hydrates',
    'caffeine': 'helps reduce puffiness around the eyes',
    'alpha arbutin': 'helps fade dark spots',
    'rosehip oil': 'a nourishing oil rich in fatty acids',
    'amino acids': 'help skin hold onto moisture',
    'oat extract': 'calms itchy, irritated skin',
    'chamomile': 'a calming plant extract',
    'ginseng': 'an antioxidant that helps skin look more energized',
    'dimethicone': 'forms a smooth, protective layer that locks in moisture',
}

CONCERN_LABELS = {
    'acne': 'breakouts', 'aging': 'fine lines', 'hyperpigmentation': 'dark spots',
    'dryness': 'dryness', 'redness': 'redness', 'pores': 'large pores',
    'dullness': 'dullness', 'dark circles': 'dark circles',
}


def ingredient_note(name):
    """Look up a key ingredient, ignoring strengths like '10%' or 'SPF 30'."""
    import re
    base = re.sub(r'\s*(\d+(\.\d+)?%|spf\s*\d+)\s*$', '', name.lower()).strip()
    return INGREDIENT_INFO.get(base)


def plain_list(items):
    items = list(items)
    if len(items) <= 1:
        return ''.join(items)
    return ', '.join(items[:-1]) + ' and ' + items[-1]


def detect_conflicts(product_ids, existing_actives=None):
    """Check recommended products against each other AND against the actives
    the user already uses (from the quiz)."""
    selected = [p for p in PRODUCTS if p['id'] in product_ids]
    all_ingredients = {}
    for p in selected:
        for ing in p['ingredients']:
            all_ingredients.setdefault(ing.lower(), []).append(p['name'])

    current_labels = set()
    for key in existing_actives or []:
        active = CURRENT_ACTIVES.get(key)
        if not active:
            continue
        current_labels.add(active['label'])
        for ing in active['ingredients']:
            all_ingredients.setdefault(ing, []).append(active['label'])

    found_conflicts = []
    for rule in CONFLICT_RULES:
        a_hits = [(ing, all_ingredients[ing]) for ing in rule['group_a'] if ing in all_ingredients]
        b_hits = [(ing, all_ingredients[ing]) for ing in rule['group_b'] if ing in all_ingredients]
        if a_hits and b_hits:
            a_products = sorted({p for _, ps in a_hits for p in ps})
            b_products = sorted({p for _, ps in b_hits for p in ps})
            found_conflicts.append({
                'severity': rule['severity'],
                'name_a': rule.get('name_a', ''),
                'name_b': rule.get('name_b', ''),
                'message': rule['message'],
                'tip': rule['tip'],
                'products_a': a_products,
                'products_b': b_products,
                'involves_current': bool(current_labels & (set(a_products) | set(b_products)))
            })
    return found_conflicts


def score_product(product, profile):
    score = 0
    skin_types = profile.get('skin_types') or ([profile.get('skin_type')] if profile.get('skin_type') else [])
    concerns = profile.get('concerns', [])
    budget = profile.get('budget', 'mid')
    sensitivities = profile.get('sensitivities', [])

    # Skin type match — score for each matching type
    product_skin = product.get('skin_types', [])
    if 'all' in product_skin:
        score += 20
    elif not product_skin:
        score += 10          # the seller doesn't say: neutral, between a match and a mismatch
    else:
        matches = sum(1 for s in skin_types if s in product_skin)
        score += matches * 20

    # Concern match
    for concern in concerns:
        if concern in product['concerns']:
            score += 20

    # Budget match
    tiers = {'budget': 0, 'mid': 1, 'luxury': 2}
    product_tier = tiers.get(product['price_tier'], 1)
    budget_tier = tiers.get(budget, 1)
    score -= abs(product_tier - budget_tier) * 15

    # Avoid doubling up on, or clashing with, actives the user already uses
    current = {i for key in profile.get('existing_actives', []) for i in CURRENT_ACTIVES.get(key, {}).get('ingredients', [])}
    if current:
        ings = {i.lower() for i in product.get('ingredients', [])}
        for rule in CONFLICT_RULES:
            a, b = set(rule['group_a']), set(rule['group_b'])
            if (current & a and ings & b) or (current & b and ings & a):
                score -= 50
        retinoids = set(CONFLICT_RULES[0]['group_a']) | {'retinal'}
        if ings & current or ('retinol' in current and ings & retinoids):
            score -= 30

    # Tie-breaker: well-reviewed products rank higher among equally good fits.
    # Ratings are shrunk toward 4.2 when there are few reviews, and the bonus (up to ~8)
    # is smaller than one skin-type or concern match (20), so fit always comes first.
    if product.get('rating'):
        n = product.get('reviews', 0)
        r = (product['rating'] * n + 4.2 * 50) / (n + 50)
        score += max(-8, min(8, (r - 4.2) * 16))
        if r < 3.6:          # clearly poorly reviewed, even after adjusting for few reviews
            score -= 20

    # Beginners get gentler products: strong exfoliating acids and retinoids rank lower
    if profile.get('experience') == 'beginner' and product.get('strong_actives'):
        score -= 12

    # Sensitivity filters
    if 'fragrance_free' in sensitivities and not product['fragrance_free']:
        score -= 40
    if 'alcohol_free' in sensitivities and not product['alcohol_free']:
        score -= 30

    return score


def build_routine(profile):
    skin_type = profile.get('skin_type', '')
    concerns = profile.get('concerns', [])

    # Step slots: cleanser, toner/exfoliant, serum, eye, moisturiser, spf, mask(weekly)
    step_types = {
        1: 'Cleanser',
        2: 'Toner',
        3: 'Serum',
        4: 'Eye Care',
        5: 'Moisturiser',
        6: 'SPF'
    }

    routine = {}
    used_brands = set()

    # Pick max 2 serums based on top concerns
    serum_slots = 2 if len(concerns) >= 2 else 1

    for step, ptype in step_types.items():
        candidates = [p for p in PRODUCTS if p['type'] == ptype]
        if not candidates:
            continue

        scored = sorted(candidates, key=lambda p: score_product(p, profile), reverse=True)

        if ptype == 'Serum':
            picked = []
            for p in scored:
                if len(picked) >= serum_slots:
                    break
                if p['brand'] not in used_brands:
                    picked.append(p)
                    used_brands.add(p['brand'])
            routine[step] = picked
        else:
            for p in scored:
                if p['brand'] not in used_brands or ptype in ('SPF', 'Eye Care'):
                    routine[step] = [p]
                    used_brands.add(p['brand'])
                    break

    # Split AM / PM
    am_routine = []
    pm_routine = []
    step_order = sorted(routine.keys())

    # Starter routine (finding 4: 6 steps felt like too much): cleanser,
    # moisturiser and SPF, plus the single best treatment serum at night.
    starter_ids = {p['id'] for s in (1, 5, 6) for p in routine.get(s, [])}
    if routine.get(3):
        starter_ids.add(routine[3][0]['id'])

    def entry_for(p):
        return {**p, 'why': build_why(p, profile), 'ingredient_notes': ingredient_notes(p),
                'starter': p['id'] in starter_ids}

    for step in step_order:
        for p in routine.get(step, []):
            entry = entry_for(p)
            if p.get('am') and step != 6:
                am_routine.append(entry)
            if p.get('pm') and step != 6:
                pm_routine.append(entry)

    # SPF is AM only
    for p in routine.get(6, []):
        am_routine.append(entry_for(p))

    # Sort by step
    am_routine.sort(key=lambda x: x['step'])
    pm_routine.sort(key=lambda x: x['step'])

    # Conflict detection
    all_ids = [p['id'] for step in routine.values() for p in step]
    conflicts = detect_conflicts(all_ids, profile.get('existing_actives', []))

    # Bonus: weekly mask recommendation
    mask_candidates = [p for p in PRODUCTS if p['type'] == 'Mask']
    mask_scored = sorted(mask_candidates, key=lambda p: score_product(p, profile), reverse=True)
    weekly_mask = mask_scored[0] if mask_scored else None

    all_products = [p for step in routine.values() for p in step]
    return {
        'am': am_routine,
        'pm': pm_routine,
        'conflicts': conflicts,
        'coverage': concern_coverage(all_products, profile),
        'weekly_mask': ({**weekly_mask, 'ingredient_notes': ingredient_notes(weekly_mask)}
                        if weekly_mask else None),
    }


def build_why(product, profile):
    skin_types = profile.get('skin_types') or ([profile.get('skin_type')] if profile.get('skin_type') else [])
    concerns = profile.get('concerns', [])
    matched = [CONCERN_LABELS.get(c, c) for c in concerns if c in product.get('concerns', [])]
    skin_match = [s for s in skin_types if s in product.get('skin_types', []) or 'all' in product.get('skin_types', [])]

    parts = []
    if matched:
        parts.append(f"Helps with your {plain_list(matched)}.")
    if skin_match:
        parts.append(f"Made for {plain_list(skin_match)} skin.")
    elif 'all' in product.get('skin_types', []):
        parts.append("Works for all skin types.")
    sentence = ' '.join(parts) if parts else 'A gentle, basic pick for this step.'
    if 'fragrance_free' in profile.get('sensitivities', []) and product.get('fragrance_free'):
        sentence += ' Fragrance-free, as you asked.'
    return sentence


def ingredient_notes(product, limit=3):
    notes = []
    for k in product.get('key_ingredients', []):
        note = ingredient_note(k)
        if note:
            notes.append({'name': k, 'note': note})
        if len(notes) >= limit:
            break
    return notes


def concern_coverage(products, profile):
    """Which of the user's concerns the routine covers (finding: a tester's
    second concern, dark circles, wasn't addressed and nothing said so)."""
    out = []
    for c in profile.get('concerns', []):
        hits = [p['name'] for p in products if c in p.get('concerns', [])]
        out.append({'concern': CONCERN_LABELS.get(c, c), 'covered': bool(hits), 'products': hits[:3]})
    return out


@app.route('/')
def index():
    return render_template('index.html', v=ASSET_VERSION)


@app.route('/api/routine', methods=['POST'])
def get_routine():
    profile = request.json
    routine = build_routine(profile)
    return jsonify(routine)


@app.route('/api/conflicts', methods=['POST'])
def check_conflicts():
    product_ids = request.json.get('product_ids', [])
    conflicts = detect_conflicts(product_ids, request.json.get('existing_actives', []))
    return jsonify({'conflicts': conflicts})


# Anonymous usage tracking: no names, emails or quiz answers beyond the step reached
ALLOWED_EVENTS = {'quiz_start', 'quiz_step', 'quiz_complete', 'confidence_rating', 'product_click',
                  'variant', 'routine_view', 'checker_run'}


# Spam protection for the public tracking endpoint:
#  - reject large requests and cap the stored value at 64 characters
#  - accept only a well-formed random visitor id
#  - rate-limit each IP to 120 events per minute (a real visitor sends ~10 per quiz)
import re as _re, time as _time, collections as _collections
_SESSION_RE = _re.compile(r'^[0-9A-Za-z-]{6,36}$')
_RATE = _collections.defaultdict(_collections.deque)
_RATE_LIMIT, _RATE_WINDOW = 120, 60.0


def _rate_limited(ip):
    now = _time.monotonic()
    q = _RATE[ip]
    while q and now - q[0] > _RATE_WINDOW:
        q.popleft()
    if len(q) >= _RATE_LIMIT:
        return True
    q.append(now)
    if len(_RATE) > 10000:          # keep memory bounded
        _RATE.clear()
    return False


@app.route('/api/event', methods=['POST'])
def track_event():
    if (request.content_length or 0) > 2048:
        return jsonify({'ok': False}), 413
    ip = (request.headers.get('X-Forwarded-For', request.remote_addr or '') or '').split(',')[0].strip()
    if _rate_limited(ip):
        return jsonify({'ok': False}), 429
    data = request.get_json(silent=True, force=True) or {}
    event = data.get('event')
    session = str(data.get('session', ''))
    if event not in ALLOWED_EVENTS or not _SESSION_RE.match(session):
        return jsonify({'ok': False}), 400
    value = data.get('value')
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        value = None
    elif isinstance(value, str):
        value = value[:64]
    record = {
        'ts': datetime.datetime.utcnow().isoformat(timespec='seconds') + 'Z',
        'event': event,
        'session': session,
        'value': value,
    }
    line = json.dumps(record)
    print('EVENT ' + line, flush=True)
    save_event(record, line)
    return jsonify({'ok': True})


@app.route('/api/search', methods=['GET'])
def search_products():
    q = (request.args.get('q') or '').lower().split()
    if not q or len(''.join(q)) < 2:
        return jsonify([])
    hits = [pid for pid, text in _SEARCH_INDEX if all(w in text for w in q)][:8]
    results = [{'id': p['id'], 'name': p['name'], 'brand': p['brand'], 'type': p['type']}
               for p in (LOOKUP[h] for h in hits)]
    # Few matches in our catalog (often drugstore or Amazon brands): also ask Open Beauty Facts
    if len(results) < 4 and request.args.get('ext') == '1':
        results += external_products.search(' '.join(q), limit=8 - len(results))
    return jsonify(results)


@app.route('/api/check-routine', methods=['POST'])
def check_routine():
    data = request.get_json(silent=True) or {}
    items = []
    for pid in data.get('product_ids', [])[:20]:
        p = LOOKUP.get(pid)
        if not p:
            continue
        full = p.get('ingredients_full')
        items.append({'name': p['name'], 'brand': p['brand'], 'skin_types': p.get('skin_types', []),
                      'ingredients': full or p.get('ingredients', []), 'partial': not full})
    for c in data.get('custom', [])[:10]:
        ings = routine_check.split_inci(str(c.get('ingredients', ''))[:6000])
        if ings:
            items.append({'name': str(c.get('name') or 'Your product')[:80], 'brand': '', 'skin_types': [],
                          'ingredients': ings, 'partial': False, 'custom': True})
    labels = {k: v['label'] for k, v in CURRENT_ACTIVES.items()}
    result = routine_check.check_routine(items, CONFLICT_RULES, data.get('existing_actives', []), labels,
                                         data.get('skin_types', []), bool(data.get('breakout_prone')))
    return jsonify(result)


@app.route('/api/ingredient-guide', methods=['GET'])
def get_ingredient_guide():
    return jsonify(INGREDIENT_GUIDE)


@app.route('/api/ingredients', methods=['GET'])
def get_ingredients():
    return jsonify(INGREDIENT_INFO)


@app.after_request
def _compress(resp):
    """Gzip large JSON responses (the product list is ~800 KB uncompressed)."""
    import gzip
    if (resp.mimetype == 'application/json' and 'gzip' in request.headers.get('Accept-Encoding', '')
            and not resp.direct_passthrough and resp.status_code == 200
            and len(resp.get_data()) > 20000 and 'Content-Encoding' not in resp.headers):
        resp.set_data(gzip.compress(resp.get_data(), 6))
        resp.headers['Content-Encoding'] = 'gzip'
        resp.headers['Vary'] = 'Accept-Encoding'
    return resp


@app.route('/api/products', methods=['GET'])
def get_products():
    """Light product list for the Products page (no full ingredient lists)."""
    keep = ('id', 'name', 'brand', 'type', 'price', 'price_tier', 'skin_types', 'concerns',
            'fragrance_free', 'alcohol_free', 'rating', 'reviews', 'review_count', 'shop_url', 'shop_label', 'amazon_url', 'sephora_search')
    return jsonify([{k: p[k] for k in keep if k in p} for p in PRODUCTS])


if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5001))
    app.run(debug=False, host='0.0.0.0', port=port)
