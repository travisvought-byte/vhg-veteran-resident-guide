"""One-off probe of the data sources for the Magic store finder (run in GitHub Actions; prints to the job log).
Reads public pages only, one request at a time, and checks robots.txt first."""
import json, re, sys, time, urllib.request, urllib.parse, urllib.robotparser

UA = 'FindBingoMagicIndex/0.1 (+https://www.findbingo.org/magic/)'
ROBOTS = {}


def allowed(url):
    p = urllib.parse.urlsplit(url)
    base = f'{p.scheme}://{p.netloc}'
    if base not in ROBOTS:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + '/robots.txt', headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                rp.parse(r.read().decode('utf-8', 'replace').splitlines())
        except Exception:
            rp.parse([])
        ROBOTS[base] = rp
    return ROBOTS[base].can_fetch(UA, url)


def get(url, data=None, headers=None, check=True):
    if check and not allowed(url):
        print('  robots.txt disallows', url)
        return None, None
    h = {'User-Agent': UA, 'Accept': '*/*'}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=200) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:300]
    except Exception as e:
        return None, repr(e)


def robots_text(base):
    s, t = get(base + '/robots.txt', check=False)
    return t if s == 200 else f'({s})'


def section(t):
    print('\n' + '=' * 8, t, '=' * 8, flush=True)


section('Wizards locator sitemap and a store page')
s, sm = get('https://locator.wizards.com/sitemap.xml')
print('sitemap', s, len(sm or ''))
locs = re.findall(r'<loc>([^<]+)</loc>', sm or '')
print('locs', len(locs))
for l in locs[:15]:
    print(' ', l)
from collections import Counter
print(Counter(re.sub(r'/[^/]+$', '/*', urllib.parse.urlsplit(l).path) for l in locs).most_common(15))
subs = [l for l in locs if l.endswith('.xml')]
for sub in subs[:3]:
    s, t2 = get(sub)
    inner = re.findall(r'<loc>([^<]+)</loc>', t2 or '')
    print('sub', sub, s, len(inner), inner[:8])
    locs += inner
stores = [l for l in locs if re.search(r'/store', l)]
print('store urls', len(stores), stores[:5])
oh = [l for l in stores if re.search(r'(?i)(/oh/|-oh-|ohio|columbus|cleveland|cincinnati)', l)]
print('ohio-looking', len(oh), oh[:10])
for u in (oh[:2] or stores[:2]):
    s, h = get(u)
    print('\nSTORE PAGE', u, s, len(h or ''))
    for m in re.finditer(r'<script[^>]*>', h or ''):
        print('  tag', m.group(0)[:160])
    nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h or '', re.S)
    if nd:
        print('  NEXT_DATA', nd.group(1)[:3000])
    for m in re.finditer(r'.{0,200}(latitude|postalAddress|"address"|streetAddress).{0,400}', h or ''):
        print('  SNIP', m.group(0)[:600])
        break
    ld = re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', h or '', re.S)
    for x in ld[:3]:
        print('  LD', x[:1500])
    text = re.sub(r'<[^>]+>', ' ', h or '')
    print('  TEXT', re.sub(r'\s+', ' ', text)[:1500])
s, home = get('https://locator.wizards.com/')
for m in list(re.finditer(r'<script[^>]*>', home or ''))[:12]:
    print('home tag', m.group(0)[:200])
for m in re.finditer(r'https://[a-z0-9.-]*wizards\.com[^"\'\s<)]*', home or ''):
    print('home url', m.group(0)[:160])

section('OpenStreetMap (Overpass): Ohio game stores')
q = ('[out:json][timeout:180];area["ISO3166-2"="US-OH"][admin_level=4]->.oh;'
     '(nwr["shop"~"^(games|hobby|collector|comics|anime|toys)$"](area.oh););out center tags;')
s, t = get('https://overpass-api.de/api/interpreter', data=urllib.parse.urlencode({'data': q}).encode(), check=False)
sites = []
try:
    els = json.loads(t)['elements']
    print('elements', len(els))
    from collections import Counter
    print(Counter(e['tags'].get('shop') for e in els))
    for e in els:
        w = e['tags'].get('website') or e['tags'].get('contact:website')
        if w:
            sites.append((e['tags'].get('name'), e['tags'].get('shop'), w))
    print('with website', len(sites))
    for x in sites[:40]:
        print(' ', x)
except Exception as ex:
    print('overpass failed', s, repr(ex), (t or '')[:300])

section('Store sites: platform, robots, meta.json, collections.json')
for name, shop, w in [x for x in sites if x[1] in ('games', 'hobby', 'collector')][:10]:
    base = w.rstrip('/')
    if not base.startswith('http'):
        base = 'https://' + base
    p = urllib.parse.urlsplit(base)
    base = f'{p.scheme}://{p.netloc}'
    print('\n--', name, base)
    rt = robots_text(base)
    print('  robots:', ' | '.join(l for l in rt.splitlines() if re.search(r'search|products|collections|json|User-agent', l))[:600])
    s, home = get(base + '/')
    marks = [k for k in ('cdn.shopify.com', 'binderpos', 'crystalcommerce', 'tcgplayerpro', 'squarespace', 'wix.com', 'woocommerce', 'square.site', 'weebly', 'ecwid', 'bigcommerce') if k in (home or '').lower()]
    mtg = len(re.findall(r'magic[: ]+the gathering|\bmtg\b', (home or ''), re.I))
    print('  home', s, 'marks', marks, 'mtg mentions', mtg)
    if 'cdn.shopify.com' in (home or ''):
        s, mj = get(base + '/meta.json')
        try:
            m = json.loads(mj)
            print('  meta:', {k: m.get(k) for k in ('name', 'city', 'province', 'ships_to_countries', 'published_products_count', 'published_collections_count')})
        except Exception:
            print('  meta', s, (mj or '')[:120])
        s, cj = get(base + '/collections.json?limit=250')
        try:
            cols = json.loads(cj)['collections']
            hits = [(c['handle'], c.get('products_count')) for c in cols if re.search(r'magic|mtg', c['handle'] + ' ' + c['title'], re.I)]
            print('  collections', len(cols), 'magic ones', hits[:25])
            sealed = [h for h, _ in hits if re.search(r'seal|booster|box|precon|commander-deck|bundle', h)]
            if sealed:
                s, pj = get(f'{base}/collections/{sealed[0]}/products.json?limit=5')
                prods = json.loads(pj)['products']
                for pr in prods[:5]:
                    print('   ', pr['title'], '|', pr.get('product_type'), '|', pr.get('vendor'), '|', [(v['title'], v['price'], v.get('available')) for v in pr['variants']][:3])
        except Exception as ex:
            print('  collections failed', s, repr(ex))
        s, pj = get(base + '/products.json?limit=3')
        try:
            for pr in json.loads(pj)['products']:
                print('   sample product:', pr['handle'], '|', pr['title'], '|', pr.get('product_type'))
        except Exception:
            print('  products.json', s)
    time.sleep(1)

