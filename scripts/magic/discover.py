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
        with urllib.request.urlopen(req, timeout=30) as r:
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


section('Wizards locator')
print(robots_text('https://locator.wizards.com')[:1500])
s, html = get('https://locator.wizards.com/', check=False)
print('status', s, 'len', len(html or ''))
srcs = re.findall(r'<script[^>]+src="([^"]+)"', html or '')
print('scripts', srcs[:20])
hosts = set()
for src in srcs[:12]:
    url = urllib.parse.urljoin('https://locator.wizards.com/', src)
    s2, js = get(url, check=False)
    if not js:
        continue
    for m in re.findall(r'https://[a-z0-9.-]+\.(?:wizards|tabletop)[a-z0-9.-]*\.[a-z]+[^"\'`\s)]*', js):
        hosts.add(m[:160])
    for m in re.finditer(r'(query|mutation)\s+(\w+)\s*\(', js):
        hosts.add('OP ' + m.group(2))
    for m in re.finditer(r'.{0,120}(searchStores|StoresNear|storeSearch|getStores|searchOrganizations|nearby).{0,200}', js):
        hosts.add('SNIP ' + m.group(0)[:320])
for h in sorted(hosts)[:120]:
    print(' ', h)
for api in ('https://api.tabletop.wizards.com', 'https://api2.tabletop.wizards.com'):
    print(api, 'robots:', robots_text(api)[:400])

section('OpenStreetMap (Overpass): Ohio game stores')
q = ('[out:json][timeout:60];area["ISO3166-2"="US-OH"][admin_level=4]->.oh;'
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

section('TCGplayer prices via tcgcsv.com')
print(robots_text('https://tcgcsv.com')[:400])
s, t = get('https://tcgcsv.com/tcgplayer/1/groups')
try:
    groups = json.loads(t)['results']
    groups.sort(key=lambda g: g.get('publishedOn') or '', reverse=True)
    print('groups', len(groups))
    for g in groups[:12]:
        print(' ', g['groupId'], g['name'], g.get('abbreviation'), g.get('publishedOn'))
    gid = next(g['groupId'] for g in groups if (g.get('publishedOn') or '') < time.strftime('%Y-%m-%d'))
    s, pt = get(f'https://tcgcsv.com/tcgplayer/1/{gid}/products')
    prods = json.loads(pt)['results']
    sealed = [p for p in prods if not any(d.get('name') == 'Rarity' for d in p.get('extendedData', []))]
    print('group', gid, 'products', len(prods), 'sealed-looking', len(sealed))
    for p in sealed[:25]:
        print('   ', p['productId'], p['name'])
    s, pr = get(f'https://tcgcsv.com/tcgplayer/1/{gid}/prices')
    pr = json.loads(pr)['results']
    ids = {p['productId'] for p in sealed}
    for x in [x for x in pr if x['productId'] in ids][:10]:
        print('   price', x)
except Exception as ex:
    print('tcgcsv failed', s, repr(ex), (t or '')[:300])

section('Scryfall')
print(robots_text('https://api.scryfall.com')[:300])
s, t = get('https://api.scryfall.com/cards/named?exact=Sol%20Ring', headers={'Accept': 'application/json'})
try:
    c = json.loads(t)
    print(c['name'], c['set_name'], c['prices'])
except Exception:
    print('scryfall', s, (t or '')[:200])
