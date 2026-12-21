#!/usr/bin/env python3
"""Every county and local veterans office has its own page (scripts/build_county_pages.py, December 21, 2026).

Checks, for every office record of every state and territory:
- the state page's office card links the same page the build writes (officePageURL in assets/guide-runtime.js
  against label() and slug() in the build), and that page exists
- the page shows the office phone, "Ask for:" only where the record names a first name, the street address with
  directions and an OpenStreetMap link only where the record publishes a street address, and every source date
- GovernmentOffice structured data with the phone, and a PostalAddress for a street address
- nearby offices are other counties of the same state, at most five, each page existing
- the sister guide lines, the visit counter, and no advertising code
- the sitemap lists each indexed page with a lastmod equal to the newest check date the page shows
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_county_pages as county  # noqa: E402
import sitemap_dates  # noqa: E402

states = json.loads((ROOT / 'states/registry.json').read_text())
records = {s['code'].lower(): json.loads((ROOT / s['offices']).read_text()) for s in states}

# The browser's link for every record, from the runtime itself.
runtime = (ROOT / 'assets/guide-runtime.js').read_text()
fn = runtime[runtime.index('function officePageURL'):runtime.index('function withDirections')]
script = fn + ('const input=JSON.parse(require("fs").readFileSync(0,"utf8"));'
               'process.stdout.write(JSON.stringify(input.map(([st,r])=>officePageURL(r,st))))')
pairs = [(st, r) for st, rows in records.items() for r in rows]
browser = json.loads(subprocess.run(['node', '-e', script], input=json.dumps(pairs), capture_output=True, text=True,
                                    check=True).stdout)

sitemap = (ROOT / 'sitemap.xml').read_text()
listed = dict(re.findall(r'<loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?', sitemap))
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

pages = asked = addressed = postal = nearby_pages = others = 0
for (st, r), link in zip(pairs, browser):
    name = county.label(r)
    want = f'counties/{st}/{county.slug(name)}.html'
    assert link == want, f'{st} {r["county"]}: state card links {link!r}, the build writes {want!r}'
    path = ROOT / want
    assert path.is_file(), want
    html = path.read_text()
    pages += 1
    main = html[html.index('<main'):html.index('</main>')]
    assert county.tel(r['phone']) in main, f'{want}: office phone'
    if r.get('contact_first_name'):
        asked += 1
        assert f'Ask for: <strong>{county.e(r["contact_first_name"])}</strong>' in main, f'{want}: ask for'
    else:
        assert 'class="ask-for"' not in main, f'{want}: no name, no ask-for line'
    card = main[:main.index('</article>')]
    street = county.street_text(r.get('address'), r.get('state') or st.upper())
    if street:
        addressed += 1
        assert county.e(county.map_url(r['address'], r.get('state') or st.upper())) in card, f'{want}: map link'
        assert 'Directions to this office' in card, f'{want}: directions'
    else:
        assert 'openstreetmap.org' not in card and 'Directions to this office' not in card, f'{want}: no street, no pin'
    for d in [r['reviewed_on'], r.get('details_reviewed_on'), r.get('contact_reviewed_on'),
              (r.get('address_evidence') or {}).get('reviewed_on') if r.get('address') else None]:
        if d:
            assert f'checked {county.when(d)}' in card, f'{want}: shows the date {d}'
    data = [json.loads(x) for x in LD.findall(html)]
    office = next(x for x in data if x.get('@type') == 'GovernmentOffice')
    assert office['telephone'] == r['phone'] and office['url'].endswith(want), f'{want}: structured data'
    if isinstance(office.get('address'), dict):
        postal += 1
        assert office['address']['@type'] == 'PostalAddress' and office['address']['addressRegion'], want
        assert office['address']['streetAddress'] in street, f'{want}: structured address from the shown address'
    if 'id="near-offices"' in main:
        nearby_pages += 1
        sec = main[main.index('id="near-offices"'):]
        sec = sec[:sec.index('</section>')]
        links = re.findall(r'<a href="([^"]+\.html)">', sec)
        assert 0 < len(links) <= county.NEARBY_OFFICES and f'{county.slug(name)}.html' not in links, f'{want}: nearby'
        assert all((path.parent / h).is_file() for h in links), f'{want}: nearby pages exist'
    if 'id="more-offices"' in main:
        others += 1
        assert r.get('other_offices') or r.get('alternate_offices') or r.get('published_alternate_offices') or \
            r.get('published_alternate_contacts'), want
    for o in r.get('other_offices') or []:
        if o.get('phone'):
            assert county.tel(o['phone']) in main, f'{want}: other office {o["phone"]}'
    # Sister guides, visit counter, no advertising code.
    assert 'mobilitytalk.org' in main and 'More free help near' in main, f'{want}: sister guides'
    assert 'assets/analytics.js' in html, f'{want}: visit counter'
    assert 'adsbygoogle' not in html and 'pagead2' not in html, f'{want}: no advertising code'
    url = county.BASE_URL + want
    if url in listed:
        assert (listed[url] or None) == sitemap_dates.lastmod(html), f'{want}: sitemap lastmod'
    else:
        assert 'noindex' in html, f'{want}: indexed pages are in the sitemap'

# The 50 states and D.C. link Afromaps; territories keep their own short list.
for s in states:
    st = s['code'].lower()
    sample = ROOT / f'counties/{st}/{county.slug(county.label(records[st][0]))}.html'
    text = sample.read_text()
    text = text[text.index('<main'):text.index('</main>')]
    if county.sister_routes.territory(s['name']):
        assert 'afromaps.org' not in text, f'{st}: territory list'
    else:
        assert 'afromaps.org/' in text and 'ninas-map.com' in text and 'yogamomtalk.com' in text, f'{st}: sister guides'

assert pages == sum(len(v) for v in records.values())
print(f'PASS: {pages} office pages ({asked} name who to ask for, {addressed} with a street address and map links, '
      f'{postal} with a structured postal address, {nearby_pages} with nearby offices, {others} with other offices), '
      'state cards link each page, sitemap dates match.')
