"""Magic store and price mining for findbingo.org/magic/ (runs in GitHub Actions: .github/workflows/magic-index.yml).

For one state at a time (Ohio first):
1. Leads. Wizards Play Network stores from the Wizards Store & Event Locator (Wizards' own list), and other game,
   hobby and comic shops from OpenStreetMap. OpenStreetMap is a lead only: a shop from it is listed only when its
   own website says it sells or plays Magic.
2. Each store's own website (robots.txt respected, one request at a time per site): does it sell or play Magic,
   what its online shop runs on, and whether it ships (Shopify stores publish the countries they ship to).
3. Prices. Shopify stores (BinderPOS stores are Shopify) publish their catalog as JSON. Only their sealed Magic
   collections are read, never the whole catalog and never the search pages robots.txt closes.
4. The baseline: TCGplayer market prices for sealed Magic products, from tcgcsv.com's daily copy.

Writes data/magic/<st>-stores.json, data/magic/<st>-prices.json and data/magic/<st>-run.json (what was read, what was
skipped and why). Reads public pages only; contacts no one; sends nothing but GET requests (and one Overpass query).
Usage: python3 scripts/magic/mine.py OH
"""
import json
import math
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import findbingo_magic  # noqa: E402  (the state bounds the published list is checked against)
import match  # noqa: E402
import wpn  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'data/magic'
UA = 'FindBingoMagicIndex/1.0 (free store finder; +https://www.findbingo.org/magic/)'
TODAY = date.today().isoformat()
STATE_NAMES = {'OH': 'Ohio'}
SPACING = 1.5          # seconds between requests to the same site
SITE_BUDGET = 40       # most requests made to any one store's site in a run
MARKET_MONTHS = 30     # TCGplayer sets released in this many months (plus preorders) are the baseline
# Hosts that serve many pages to every visitor (a price file per set, a page per store): their own spacing and budget.
HOSTS = {'https://tcgcsv.com': (0.25, 900), 'https://locator.wizards.com': (1.0, 600), 'https://geocoding.geo.census.gov': (0.5, 600)}
# Public Overpass servers, tried in turn: the main one is often busy.
OVERPASS = ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
            'https://overpass.private.coffee/api/interpreter')
# TCGplayer groups that are not sets sold sealed in stores.
NOT_A_SET = re.compile(r'promo|token|art series|playtest|oversized|championship|minigame|substitute|front card|jumpstart front|'
                       r'arena|mtgo|alchemy|heroes of the realm|celebration|judge|prerelease cards|unknown event', re.I)
CHAINS = re.compile(r'\b(gamestop|eb games|target|walmart|barnes|books.a.million|hobby lobby|michaels|party city|spencer|hot topic|'
                    r'build.a.bear|five below|toys ?r ?us|dollar|joann|best buy|meijer|kroger|walgreens|cvs)\b', re.I)
MAGIC_WORDS = re.compile(r'magic\s*[:\-–]?\s*the\s*gathering|\bmtg\b|friday night magic|\bfnm\b|commander night|wizards play network', re.I)
SEALED_COLLECTION = re.compile(r'seal|booster|box|bundle|precon|commander|deck|starter|preorder|pre-order|product', re.I)
NOT_SEALED_COLLECTION = re.compile(r'single|card|accessor|supplie|sleeve|playmat|binder|token|art', re.I)
PLATFORM_MARKS = (('binderpos', ('binderpos',)), ('crystal-commerce', ('crystalcommerce', 'crystal commerce')),
                  ('tcgplayer-pro', ('tcgplayerpro', 'tcgplayer pro')), ('shopify', ('cdn.shopify.com', 'shopify.theme', 'myshopify.com')),
                  ('square', ('square.site', 'squareup.com', 'editmysite.com', 'weebly')), ('wix', ('wixstatic.com', 'wix.com')),
                  ('woocommerce', ('woocommerce',)), ('bigcommerce', ('bigcommerce',)), ('squarespace', ('squarespace',)),
                  ('ecwid', ('ecwid',)), ('godaddy', ('godaddy', 'wsimg.com')))
SOCIAL = re.compile(r'(facebook|fb|instagram|twitter|x|tiktok|linktr|yelp|google)\.(com|ee|me)', re.I)

LOG = {'started': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'requests': 0, 'skipped': [], 'notes': []}
_hosts, _hosts_lock = {}, threading.Lock()


def note(*a):
    msg = ' '.join(str(x) for x in a)
    print(msg, flush=True)
    LOG['notes'].append(msg[:300])


class Site:
    """One host: its robots.txt, a request budget and spacing between requests."""

    def __init__(self, base):
        self.base, self.last, self.used, self.lock = base, 0.0, 0, threading.Lock()
        self.spacing, self.budget = HOSTS.get(base, (SPACING, SITE_BUDGET))
        self.robots = None

    def can(self, url):
        if self.robots is None:
            rp = urllib.robotparser.RobotFileParser()
            status, text = raw(self.base + '/robots.txt', self)
            if status == 200 and text:
                rp.parse(text.splitlines())
            elif status in (401, 403):
                rp.disallow_all = True
            else:
                rp.parse([])
            self.robots = rp
        return self.robots.can_fetch(UA, url)


def site_for(url):
    p = urllib.parse.urlsplit(url)
    base = f'{p.scheme}://{p.netloc}'.lower()
    with _hosts_lock:
        return _hosts.setdefault(base, Site(base))


def raw(url, site, data=None, headers=None, timeout=30):
    with site.lock:
        if site.used >= site.budget:
            return None, 'budget'
        wait = site.last + site.spacing - time.time()
        if wait > 0:
            time.sleep(wait)
        site.used += 1
        LOG['requests'] += 1
        h = {'User-Agent': UA, 'Accept': 'text/html,application/json;q=0.9,*/*;q=0.5'}
        h.update(headers or {})
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read(6_000_000)
                return r.status, body.decode(r.headers.get_content_charset() or 'utf-8', 'replace')
        except urllib.error.HTTPError as e:
            return e.code, ''
        except Exception as e:  # timeouts, TLS and DNS failures: recorded, never retried around
            return None, type(e).__name__
        finally:
            site.last = time.time()


def get(url, data=None, headers=None, robots=True, timeout=30):
    site = site_for(url)
    if robots and not site.can(url):
        return 'robots', ''
    return raw(url, site, data, headers, timeout)


def get_json(url, **kw):
    status, text = get(url, **kw)
    if status != 200:
        return status, None
    try:
        return status, json.loads(text)
    except ValueError:
        return 'not-json', None


# ---- 1. Leads -------------------------------------------------------------------------------------------

def osm_leads(state):
    q = (f'[out:json][timeout:150];area["ISO3166-2"="US-{state}"][admin_level=4]->.a;('
         'nwr["shop"~"^(games|hobby|collector|comics|anime|toys|video_games)$"](area.a););out center tags;')
    # Overpass's robots.txt is for its web pages; its query address is the public API OpenStreetMap documents for this.
    data = None
    for endpoint in OVERPASS:
        status, data = get_json(endpoint, data=urllib.parse.urlencode({'data': q}).encode(), robots=False, timeout=200)
        if data and 'elements' in data:
            break
        note('openstreetmap: no answer from', endpoint, status, str((data or {}).get('remark', ''))[:120])
        LOG['skipped'].append({'source': endpoint, 'why': str(status)})
        data = None
    if not data:
        return []
    leads = []
    for e in data.get('elements', []):
        t = e.get('tags', {})
        name = t.get('name')
        if not name or CHAINS.search(name + ' ' + t.get('brand', '')):
            continue
        lat, lon = (e.get('lat'), e.get('lon')) if 'lat' in e else (e.get('center', {}).get('lat'), e.get('center', {}).get('lon'))
        street = ' '.join(x for x in (t.get('addr:housenumber'), t.get('addr:street')) if x)
        leads.append({'name': name, 'lat': lat, 'lon': lon, 'address': street, 'city': t.get('addr:city', ''),
                      'zip': (t.get('addr:postcode') or '')[:5], 'website': t.get('website') or t.get('contact:website') or '',
                      'shop': t.get('shop', ''), 'osm': f"https://www.openstreetmap.org/{e['type']}/{e['id']}", 'wpn': False})
    note('openstreetmap leads', len(leads))
    return leads


def km(a, b):
    if None in (a.get('lat'), a.get('lon'), b.get('lat'), b.get('lon')):
        return 1e9
    p = math.pi / 180
    x = (b['lon'] - a['lon']) * p * math.cos((a['lat'] + b['lat']) * p / 2)
    y = (b['lat'] - a['lat']) * p
    return 6371 * math.hypot(x, y)


def same_store(a, b):
    na, nb = set(match.norm(a['name']).split()) - {'the', 'and', 'games', 'game', 'llc', 'inc'}, set(match.norm(b['name']).split()) - {'the', 'and', 'games', 'game', 'llc', 'inc'}
    shared = len(na & nb) / max(1, min(len(na), len(nb)))
    d = km(a, b)
    return d < 0.25 or (d < 2 and shared >= 0.5) or (host(a.get('website')) and host(a.get('website')) == host(b.get('website')))


def host(url):
    if not url:
        return ''
    if not re.match(r'https?://', url):
        url = 'https://' + url
    h = urllib.parse.urlsplit(url).netloc.lower()
    return h[4:] if h.startswith('www.') else h


def merge(wpn_rows, osm_rows):
    # Big chains (GameStop, Target) are left out: this is a guide to local game stores.
    stores = [dict(r) for r in wpn_rows if not CHAINS.search(r['name'])]
    for o in osm_rows:
        twin = next((s for s in stores if same_store(s, o)), None)
        if twin:
            for k in ('website', 'address', 'city', 'zip'):
                if not twin.get(k) and o.get(k):
                    twin[k] = o[k]
            if twin.get('lat') is None and o.get('lat') is not None:
                twin['lat'], twin['lon'], twin['pin'] = o['lat'], o['lon'], 'openstreetmap'
            twin['osm'] = o['osm']
        else:
            stores.append(dict(o))
    return stores


def place(s, zips, bounds):
    """Coordinates for a store that has none: the Census Bureau's address finder, else the middle of its ZIP code."""
    if s.get('lat') is not None:
        s.setdefault('pin', 'openstreetmap')
    elif s.get('address') and (s.get('city') or s.get('zip')):
        line = ', '.join(x for x in (s['address'], s.get('city'), f"{s.get('state', '')} {s.get('zip', '')}".strip()) if x)
        st, data = get_json('https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?'
                            + urllib.parse.urlencode({'address': line, 'benchmark': 'Public_AR_Current', 'format': 'json'}), timeout=40)
        hits = ((data or {}).get('result') or {}).get('addressMatches') or []
        if hits:
            c = hits[0]['coordinates']
            s['lat'], s['lon'], s['pin'] = round(c['y'], 5), round(c['x'], 5), 'census'
            if not s.get('city'):
                s['city'] = (hits[0].get('addressComponents') or {}).get('city', '').title()
    if s.get('lat') is None and s.get('zip') in zips:
        s['lat'], s['lon'], s['pin'] = round(zips[s['zip']][0], 4), round(zips[s['zip']][1], 4), 'zip'
    if s.get('lat') is not None and s.get('pin') != 'zip' and not s.get('city'):
        # The town the pin sits in, from the Census Bureau's map of places, when the listing names none.
        st, data = get_json('https://geocoding.geo.census.gov/geocoder/geographies/coordinates?' + urllib.parse.urlencode(
            {'x': s['lon'], 'y': s['lat'], 'benchmark': 'Public_AR_Current', 'vintage': 'Current_Current',
             'layers': 'Incorporated Places,County Subdivisions', 'format': 'json'}), timeout=40)
        geo = ((data or {}).get('result') or {}).get('geographies') or {}
        for layer in ('Incorporated Places', 'County Subdivisions'):
            if geo.get(layer):
                s['city'] = geo[layer][0].get('BASENAME', '')
                break
    lat0, lat1, lon0, lon1 = bounds
    if s.get('lat') is not None and not (lat0 <= s['lat'] <= lat1 and lon0 <= s['lon'] <= lon1):
        for k in ('lat', 'lon', 'pin'):
            s.pop(k, None)
    return s


# ---- 2. Each store's own website ----------------------------------------------------------------------------

def base_url(website):
    """'https://www.store.com/' from what a listing gives ('www.store.com', 'https:// https://store.com/shop'), or ''."""
    w = re.sub(r'\s+', '', website or '')
    while re.match(r'https?:/*', w, re.I):
        w = re.sub(r'^https?:/*', '', w, flags=re.I)
    host = w.split('/')[0].split('?')[0].lower()
    return f'https://{host}' if re.fullmatch(r'[a-z0-9-]+(\.[a-z0-9-]+)+', host) else ''


def platform_of(html):
    low = html.lower()
    found = [name for name, marks in PLATFORM_MARKS if any(m in low for m in marks)]
    if 'binderpos' in found:
        return 'binderpos'
    return found[0] if found else 'website'


def check_site(s):
    s.setdefault('platform', None)
    s.setdefault('magic_on_site', False)
    s.setdefault('ships', None)
    base = base_url(s.get('website') or '')
    if not base or SOCIAL.search(host(base)):
        s['site_status'] = 'social-only' if base else 'no-website'
        if not base:
            s.pop('website', None)
        return s
    s['website'] = base + '/'
    status, html = get(base + '/')
    if status != 200:
        s['site_status'] = f'home-{status}'
        LOG['skipped'].append({'store': s['name'], 'url': base + '/', 'why': str(status) if status is not None else html})
        return s
    s['site_status'] = 'read'
    s['site_read_on'] = TODAY
    s['platform'] = platform_of(html)
    s['magic_on_site'] = bool(MAGIC_WORDS.search(html))
    if s['platform'] in ('shopify', 'binderpos'):
        st, meta = get_json(base + '/meta.json')
        if meta:
            countries = meta.get('ships_to_countries') or []
            s['ships'] = 'US' in countries
            s['shop_city'] = meta.get('city') or ''
        cols = []
        for page in (1, 2, 3):
            st, data = get_json(f'{base}/collections.json?limit=250&page={page}')
            got = (data or {}).get('collections') or []
            cols += got
            if len(got) < 250:
                break
        magic = [c for c in cols if re.search(r'magic|mtg', c.get('handle', '') + ' ' + c.get('title', ''), re.I)]
        if magic:
            s['magic_on_site'] = True
        s['_collections'] = magic
    return s


# ---- 3. Store prices --------------------------------------------------------------------------------------

def sealed_collections(cols):
    """[(collection, pages to read)]: the store's sealed Magic collections, or else its one big Magic collection, whose
    singles are skipped by product type and title."""
    picks = [c for c in cols if SEALED_COLLECTION.search(c['handle'] + ' ' + c['title']) and not NOT_SEALED_COLLECTION.search(c['handle'] + ' ' + c['title'])]
    if picks:
        picks.sort(key=lambda c: (c.get('products_count') or 0))
        return [(c, 4) for c in picks[:4]]
    rest = [c for c in cols if not NOT_SEALED_COLLECTION.search(c['handle'] + ' ' + c['title'])]
    if not rest:
        return []
    big = max(rest, key=lambda c: c.get('products_count') or 0)
    return [(big, min(12, max(1, math.ceil((big.get('products_count') or 250) / 250))))]


def store_offers(s):
    base = s['website'].rstrip('/')
    offers, seen = [], set()
    for c, pages in sealed_collections(s.pop('_collections', [])):
        for page in range(1, pages + 1):
            st, data = get_json(f"{base}/collections/{c['handle']}/products.json?limit=250&page={page}")
            prods = (data or {}).get('products') or []
            for p in prods:
                if p['id'] in seen or re.search(r'single', p.get('product_type') or '', re.I) or not match.kind_of(p.get('title')):
                    continue
                seen.add(p['id'])
                variants = [v for v in p.get('variants', []) if v.get('price')]
                if not variants:
                    continue
                avail = [v for v in variants if v.get('available')]
                pick = min(avail or variants, key=lambda v: float(v['price']))
                if float(pick['price']) <= 0:
                    continue
                offers.append({'store': s['id'], 'title': p['title'][:140], 'price': round(float(pick['price']), 2),
                               'in_stock': bool(avail), 'url': f"{base}/products/{p['handle']}"})
            if len(prods) < 250:
                break
    s['offers_read_on'] = TODAY
    return offers


# ---- 4. TCGplayer market prices (tcgcsv.com) -----------------------------------------------------------

def market():
    tc = 'https://tcgcsv.com/tcgplayer/1'
    st, data = get_json(tc + '/groups')
    groups = (data or {}).get('results') or []
    if not groups:
        LOG['skipped'].append({'source': 'tcgcsv groups', 'why': str(st)})
        return {}, {}, []
    lo = date.today() - timedelta(days=int(MARKET_MONTHS * 30.5))
    # A set's publishedOn is its release day at midnight; product lines with no release day (Box Sets, Secret Lair) carry the time
    # TCGplayer last touched them instead, so they are left out along with promos, tokens and digital-only groups.
    recent = [g for g in groups if (g.get('publishedOn') or '')[:10] >= lo.isoformat() and (g.get('publishedOn') or '').endswith('T00:00:00')
              and not NOT_A_SET.search(g['name'])]
    names = match.set_names(recent)
    products = []
    for g in recent:
        st, pd = get_json(f"{tc}/{g['groupId']}/products")
        st2, pr = get_json(f"{tc}/{g['groupId']}/prices")
        if not pd or not pr:
            LOG['skipped'].append({'source': f"tcgcsv group {g['groupId']}", 'why': f'{st}/{st2}'})
            continue
        prices = {}
        for x in pr.get('results', []):
            if x.get('marketPrice') and x.get('subTypeName', 'Normal') == 'Normal':
                prices[x['productId']] = x['marketPrice']
        for p in pd.get('results', []):
            if any(d.get('name') == 'Rarity' for d in p.get('extendedData', [])) or p['productId'] not in prices:
                continue
            products.append({'id': p['productId'], 'name': p['name'], 'set': re.sub(r'^Commander\s*[:\-]\s*', '', g['name']),
                             'released': (g.get('publishedOn') or '')[:10], 'market': round(prices[p['productId']], 2),
                             'url': p.get('url') or f"https://www.tcgplayer.com/product/{p['productId']}"})
    note('tcgplayer groups', len(recent), 'sealed products with a market price', len(products))
    return names, match.index_market(products, names), products


# ---- Run ------------------------------------------------------------------------------------------------

def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', match.norm(text)).strip('-')[:60]


def main(state):
    OUT.mkdir(parents=True, exist_ok=True)
    wpn_rows = wpn.leads(state, get, note, LOG)
    osm_rows = osm_leads(state)
    stores = merge(wpn_rows, osm_rows)
    note('candidate stores', len(stores), 'from wpn', len(wpn_rows))
    with ThreadPoolExecutor(8) as ex:
        stores = list(ex.map(check_site, stores))
    keep = [s for s in stores if s.get('wpn') or s.get('magic_on_site')]
    zips = json.loads((ROOT / 'data/public/us-zip-centroids.json').read_text())
    for s in keep:
        s['state'] = state
        place(s, zips, findbingo_magic.BOUNDS[state])
    note('pins', {k: sum(1 for s in keep if s.get('pin') == k) for k in ('openstreetmap', 'census', 'zip', None)})
    ids = set()
    for s in keep:
        sid = f"{state.lower()}-{slug(s['name'])}-{slug(s.get('city') or s.get('shop_city') or '')}".strip('-')
        while sid in ids:
            sid += '-2'
        ids.add(sid)
        s['id'] = sid
    names, market_index, market_all = market()
    priced = [s for s in keep if s.get('platform') in ('shopify', 'binderpos') and s.get('_collections')]
    with ThreadPoolExecutor(8) as ex:
        offer_lists = list(ex.map(store_offers, priced))
    offers = []
    for lst in offer_lists:
        for o in lst:
            m = match.match(o['title'], names, market_index)
            # A price far from the market is more likely a wrong match (a pack read as a box) than a bargain: not compared.
            if m and 0.4 <= o['price'] / m['market'] <= 2.5:
                o['item'] = m['id']
            elif m:
                LOG['skipped'].append({'offer': o['url'], 'why': f"price {o['price']} against market {m['market']} for {m['name']}"})
            offers.append(o)
    used = {o['item'] for o in offers if o.get('item')}
    items = [dict(p, kind=match.kind_of(p['name'])) for p in market_all if p['id'] in used]
    public = ('id', 'name', 'address', 'city', 'zip', 'lat', 'lon', 'pin', 'website', 'phone', 'wpn', 'wpn_premium', 'platform', 'ships',
              'magic_on_site', 'site_status', 'site_read_on', 'offers_read_on', 'source', 'source_url', 'osm')
    rows = sorted(({k: s.get(k) for k in public if s.get(k) not in (None, '')} for s in keep), key=lambda r: (r.get('city') or '', r['name']))
    for r in rows:
        r.setdefault('wpn', False)
        r.setdefault('magic_on_site', False)
    # A source that failed (the locator down, a block) must not shrink the published list: stop and keep last month's.
    before = OUT / f'{state.lower()}-stores.json'
    if before.exists():
        was = len(json.loads(before.read_text())['stores'])
        if len(rows) < 0.6 * was:
            (OUT / f'{state.lower()}-run.json').write_text(json.dumps(LOG, indent=1, ensure_ascii=False) + '\n')
            sys.exit(f'Only {len(rows)} stores this run against {was} last time: kept the old lists. See {state.lower()}-run.json.')
    (OUT / f'{state.lower()}-stores.json').write_text(json.dumps({
        'state': state, 'checked_on': TODAY,
        'sources': ['Wizards Store & Event Locator (Wizards Play Network stores)', 'Each store’s own website',
                    'OpenStreetMap (leads only; a shop from it is listed only when its own website mentions Magic)'],
        'stores': rows}, indent=1, ensure_ascii=False) + '\n')
    (OUT / f'{state.lower()}-prices.json').write_text(json.dumps({
        'state': state, 'checked_on': TODAY,
        'baseline': 'TCGplayer market price (sealed, English), from tcgcsv.com’s daily copy of TCGplayer’s prices',
        'items': sorted(items, key=lambda i: (match.KIND_ORDER.index(i['kind']) if i['kind'] in match.KIND_ORDER else 99, i['name'])),
        'offers': sorted(offers, key=lambda o: (o['store'], o['title']))}, indent=1, ensure_ascii=False) + '\n')
    LOG.update(finished=datetime.now(timezone.utc).isoformat(timespec='seconds'), candidates=len(stores), listed=len(rows),
               wpn=len(wpn_rows), osm=len(osm_rows), priced_stores=len(priced), offers=len(offers), matched=sum(1 for o in offers if o.get('item')),
               platforms={p: sum(1 for r in rows if r.get('platform') == p) for p in sorted({str(r.get('platform')) for r in rows})})
    (OUT / f'{state.lower()}-run.json').write_text(json.dumps(LOG, indent=1, ensure_ascii=False) + '\n')
    note('listed', len(rows), 'priced stores', len(priced), 'offers', len(offers), 'matched', LOG['matched'], 'platforms', LOG['platforms'])
    for x in LOG['skipped'][:40]:
        print('skipped', json.dumps(x, ensure_ascii=False)[:240])


if __name__ == '__main__':
    main((sys.argv[1] if len(sys.argv) > 1 else 'OH').upper())
