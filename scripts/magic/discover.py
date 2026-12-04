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


section('Wizards locator: an Ohio search page from the sitemap')
s, sm = get('https://locator.wizards.com/sitemap/en.xml')
urls = [u.replace('&amp;', '&') for u in re.findall(r'<loc>([^<]+)</loc>', sm or '')]
oh = [u for u in urls if '%2C%20OH&' in u]
print('sitemap urls', len(urls), 'ohio', len(oh), [urllib.parse.unquote(u.split('query=')[1].split('&')[0]) for u in oh])
page = (oh or ['https://locator.wizards.com/search?searchType=stores&query=Columbus%2C%20OH&page=1'])[0]
s, html = get(page)
html = html or ''
print('page', page, s, len(html))
for mk in ('__remixContext', '__NEXT_DATA__', '__NUXT__', '__sveltekit', '__APOLLO_STATE__', '__staticRouterHydrationData', 'window.__', 'streetAddress', 'postalCode', 'latitude', 'telephone', '"Store"', 'LocalBusiness', 'graphql'):
    print(' marker', mk, html.count(mk))
for m in re.finditer(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S):
    print(' ld+json', m.group(1)[:1500])
for mk in ('streetAddress', 'postalCode', 'window.__'):
    i = html.find(mk)
    if i >= 0:
        print(' around', mk, repr(html[max(0, i - 600):i + 900]))
print(' visible text sample', re.sub(r'\s+', ' ', re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>', ' ', html, flags=re.S))[:1500])

section('OpenStreetMap (Overpass): Ohio game stores')
q = ('[out:json][timeout:120];area["ISO3166-2"="US-OH"][admin_level=4]->.oh;'
     '(nwr["shop"~"^(games|hobby|collector|comics|anime|toys)$"](area.oh););out center tags;')
sites = []
for ep in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
           'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter'):
    t0 = time.time()
    s, t = get(ep, data=urllib.parse.urlencode({'data': q}).encode(), check=False)
    try:
        els = json.loads(t)['elements']
    except Exception as ex:
        print('overpass failed', ep, s, round(time.time() - t0), repr(ex), (t or '')[:200])
        continue
    print('overpass ok', ep, round(time.time() - t0), 'elements', len(els))
    from collections import Counter
    print(Counter(e['tags'].get('shop') for e in els))
    for e in els:
        w = e['tags'].get('website') or e['tags'].get('contact:website')
        if w:
            sites.append((e['tags'].get('name'), e['tags'].get('shop'), w))
    print('with website', len(sites))
    for x in sites[:40]:
        print(' ', x)
    break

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

