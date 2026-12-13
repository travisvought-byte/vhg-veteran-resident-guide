#!/usr/bin/env python3
"""State veterans homes (scripts/build_state_homes.py): every listing named in data/state-veterans-homes.json exists and
sits in its own state; every home keeps its listing's fields and has an https source and a check date; each state and
D.C. has a page, in the sitemap and linked from its state guide; every county page in the 50 states and D.C. has the
state's homes; a map pin sits only on a street address the Census Geocoder matched, never on a ZIP code's middle; every
link inside the guide resolves; and there is no crisis banner at the top of the pages.

Run: python3 tests/state_homes.py
"""
import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_state_homes as b  # noqa: E402


def fail(msg):
    sys.exit('FAIL state homes: ' + msg)


def main():
    picked = json.loads(b.SELECTION.read_text())['states']
    found = b.listings()
    states = b.states()
    codes = {s['code'] for s in states}
    if set(picked) != codes:
        fail(f'selection covers {sorted(set(picked) ^ codes)} differently from the 50 states and D.C.')
    for code, spec in picked.items():
        if not spec['listings'] and not spec.get('note'):
            fail(f'{code} has neither a home nor a note')
        for lid in spec['listings']:
            if lid not in found:
                fail(f'{code}: listing {lid} is not in data/opportunities/')
            if found[lid]['state'] != code:
                fail(f'{lid} is listed under {code}')
    data = json.loads((ROOT / b.PUBLIC).read_text())
    homes = data['homes']
    if sum(r['kind'] == 'home' for r in homes) < 150:
        fail('fewer than 150 homes')
    for r in homes:
        if urlsplit(r['source_url']).scheme != 'https' or not r.get('checked_on'):
            fail(f'{r["record_id"]}: source must be https with a check date')
        if r.get('apply_url') and urlsplit(r['apply_url']).scheme != 'https':
            fail(f'{r["record_id"]}: apply link must be https')
        if r.get('listing_id'):
            lst = found[r['listing_id']]
            missing = [k for k in lst if k not in r]
            if missing:
                fail(f'{r["record_id"]}: dropped listing fields {missing}')
        if r.get('point') == 'street' and not r.get('geocode_match'):
            fail(f'{r["record_id"]}: street point without a geocoder match')
    by_id = {r['record_id']: r for r in homes}
    sitemap = (ROOT / 'sitemap.xml').read_text()
    if b.BASE_URL + b.FOLDER + '/' not in sitemap:
        fail('hub not in the sitemap')
    hub = (ROOT / b.FOLDER / 'index.html').read_text()
    for s in states:
        low = s['code'].lower()
        path = ROOT / b.FOLDER / low / 'index.html'
        if not path.is_file():
            fail(f'no page for {s["code"]}')
        html = path.read_text()
        if f'{b.BASE_URL}{b.FOLDER}/{low}/' not in sitemap:
            fail(f'{s["code"]} page not in the sitemap')
        if f'href="{low}/"' not in hub:
            fail(f'hub does not link {s["code"]}')
        guide = (ROOT / s['page']).read_text()
        if f'href="{b.FOLDER}/{low}/"' not in guide:
            fail(f'{s["page"]} does not link its state veterans homes page')
        main = html.split('<main id="main">', 1)[1]
        if re.match(r'\s*<section class="notice"', main) or 'Need help now?' in main[:600]:
            fail(f'{s["code"]}: crisis banner at the top')
        for rid, attrs in re.findall(r'<article class="home" id="([^"]+)"([^>]*)>', html):
            rec = by_id.get(unescape(rid))
            if not rec:
                fail(f'{s["code"]}: card {rid} not in the data')
            if 'data-pm-lat' in attrs and rec.get('point') != 'street':
                fail(f'{rid}: pinned without a street-address match')
        for href in set(re.findall(r'href="([^"#?]+)', html)):
            if re.match(r'(https?:|mailto:|tel:|sms:)', href):
                if href.startswith('http:'):
                    fail(f'{s["code"]}: http link {href}')
                continue
            target = (path.parent / href).resolve()
            if target.is_dir():
                target = target / 'index.html'
            if not target.is_file():
                fail(f'{s["code"]}: broken link {href}')
    counted = 0
    for s in states:
        for rec in json.loads((ROOT / s['offices']).read_text()):
            from build_county_pages import label, slug
            page = ROOT / 'counties' / s['code'].lower() / f'{slug(label(rec))}.html'
            if 'id="svh-h"' not in page.read_text():
                fail(f'{page.relative_to(ROOT)} has no state veterans homes section')
            counted += 1
    pinned = sum(r.get('point') == 'street' for r in homes)
    print(f'PASS state homes: {sum(r["kind"] == "home" for r in homes)} homes and {sum(r["kind"] == "system" for r in homes)} statewide '
          f'listings in {len(states)} state pages, {pinned} pinned on matched street addresses, on {counted} county pages.')


if __name__ == '__main__':
    main()
