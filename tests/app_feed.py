#!/usr/bin/env python3
"""The phone app's offline data (app/v1/, guide-feed version 1, built by scripts/app_feed.py): one file per state,
D.C. and territory in the registry, plus U.S.-wide and outside the U.S.; each file matches the manifest's count, size
and SHA-1; every listing names its source and the date it was checked; points are VA's own coordinates or a labeled
county middle, never presented as a street address; and no personal names from the county lists are published."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import app_feed  # noqa: E402

FEED = ROOT / 'app/v1'
DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
m = json.loads((FEED / 'manifest.json').read_text(encoding='utf-8'))
assert m['format'] == 'guide-feed' and m['version'] == 1, 'format'
assert m['guide']['id'] == 'veterans' and m['guide']['site'] == 'https://guide.vethomeguard.org/'
registry = [s['code'] for s in json.loads((ROOT / 'states/registry.json').read_text())]
codes = [r['code'] for r in m['regions']]
assert codes == registry + ['US', 'WORLD'], codes
cats = {c['key'] for c in m['categories']}
groups = {g['key'] for g in m['groups']}
assert all(c['group'] in groups for c in m['categories'])
assert len(m['edition']) == 12 and DATE.match(m['updated'])

total = 0
for r in m['regions']:
    body = (FEED / r['file']).read_bytes()
    assert len(body) == r['bytes'] and hashlib.sha1(body).hexdigest() == r['sha1'], r['code']
    data = json.loads(body)
    assert data['format'] == 'guide-feed' and data['region'] == r['code'] and len(data['listings']) == r['count'], r['code']
    assert r['kind'] in ('state', 'territory', 'national', 'world'), r['code']
    if r['kind'] == 'state':
        assert r['box'] and r['count'] > 20, r['code']
    ids = set()
    for x in data['listings']:
        where = f"{r['code']}/{x['id']}"
        assert x['id'] not in ids, where
        ids.add(x['id'])
        assert x['region'] == r['code'] and x['name'] and x['category'] in cats and x['group'] in groups, where
        assert x['category'] in x['categories'] and all(c in cats for c in x['categories']), where
        assert x['source']['url'].startswith('http') and DATE.match(x['source']['checked']), where
        assert x['page'].startswith('https://guide.vethomeguard.org/'), where
        assert isinstance(x['notes'], list) and isinstance(x['more'], dict), where
        for p in x['points']:
            assert p['precision'] in ('address', 'county') and -90 <= p['lat'] <= 90 and -180 <= p['lon'] <= 180, where
            # Only VA's own coordinates count as a street location; everything else is a labeled county middle.
            assert (p['precision'] == 'address') == (x['category'] in set(app_feed.VA_KIND.values())), where
        if x['address']:
            assert re.search(r'\d', x['address']['line']), where
        for key in app_feed.PRIVATE:
            assert key not in x['more'], (where, key)
    total += r['count']
assert total > 9000, total

# Ohio: every county office, Ohio's own programs (the federal ones live once, under U.S.-wide), and the Delaware
# County office at the middle of Delaware County.
oh = json.loads((FEED / 'regions/oh.json').read_text(encoding='utf-8'))['listings']
offices = [x for x in oh if x['category'] == 'county_office']
assert len(offices) == 88, len(offices)
federal = set(json.loads((ROOT / 'data/public/federal-resource-ids.json').read_text()))
assert not federal & {x['id'] for x in oh}
us = json.loads((FEED / 'regions/us.json').read_text(encoding='utf-8'))['listings']
assert federal <= {x['id'] for x in us}
dela = next(x for x in offices if x['id'] == 'office-delaware-county')
assert dela['points'][0]['precision'] == 'county' and dela['page'].endswith('/counties/oh/delaware-county.html')

# The build writes exactly what scripts/app_feed.py makes.
for name, text in app_feed.outputs(ROOT).items():
    assert (ROOT / name).read_text(encoding='utf-8') == text, f'{name} is out of date: run python3 scripts/build_public.py'
print(f'PASS: app feed, {len(m["regions"])} regions and {total} listings, each with its source and check date.')
