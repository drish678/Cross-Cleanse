"""Look up products we don't have in Open Beauty Facts, a free open cosmetics database
(https://world.openbeautyfacts.org, data under the Open Database License, so we credit it).

Used only when our own catalog has few matches. Runs on the server (Render can reach it),
caches answers, and fails quietly: if the lookup is slow or down, search still works.
"""
import json
import time
import urllib.parse
import urllib.request

API = 'https://world.openbeautyfacts.org/cgi/search.pl'
UA = 'CrossCleanse/1.0 (student project; https://cross-cleanse.onrender.com)'
_cache = {}          # query -> (time, results)
CACHE_SECONDS = 6 * 3600
TIMEOUT = 4


def _ingredients(p):
    for key in ('ingredients_text_en', 'ingredients_text'):
        txt = (p.get(key) or '').strip()
        if txt.count(',') >= 3:            # a real list, not a single word
            return txt[:6000]
    return ''


def _fetch(q):
    params = {'search_terms': q, 'search_simple': 1, 'action': 'process', 'json': 1, 'page_size': 12,
              'fields': 'code,product_name,product_name_en,brands,ingredients_text,ingredients_text_en'}
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(params), headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))


def search(q, limit=6, fetch=None):
    q = ' '.join(q.lower().split())[:60]
    if len(q) < 3:
        return []
    hit = _cache.get(q)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]
    try:
        data = (fetch or _fetch)(q)
    except Exception:
        return []                           # never break search because the outside database is down
    out, seen = [], set()
    for p in data.get('products', []):
        name = (p.get('product_name_en') or p.get('product_name') or '').strip()
        ings = _ingredients(p)
        if not name or not ings:
            continue
        brand = (p.get('brands') or '').split(',')[0].strip()
        key = (name.lower(), brand.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({'ext': True, 'name': name[:80], 'brand': brand[:40], 'ingredients': ings,
                    'code': str(p.get('code') or '')[:20]})
        if len(out) >= limit:
            break
    if len(_cache) > 500:
        _cache.clear()
    _cache[q] = (time.time(), out)
    return out
