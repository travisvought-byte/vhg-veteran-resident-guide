"""Local causes on Ohio town pages of findbingo.org (scripts/bingo_local_causes.py, data/public/bingo-local-causes.json).

Every listed cause is a registered 501(c)(3) with an EIN and the day that was checked, and appears on the town page of each
town it names, with its link and the introduction line. Town pages for other towns carry no cause section.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import bingo_local_causes  # noqa: E402

OHIO = ROOT / 'bingo-site/findbingo/ohio'
data = json.loads((ROOT / bingo_local_causes.DATA).read_text(encoding='utf-8'))
assert data['entries'], 'at least one local cause is listed'

slugs = {}
for entry in data['entries']:
    name = entry['name']
    assert bingo_local_causes.shown(entry), f'{name}: needs a name, EIN, 501(c)(3) status, IRS check date, link and summary'
    assert re.fullmatch(r'\d{2}-\d{7}', entry['ein']), f'{name}: EIN written as 12-3456789'
    date.fromisoformat(entry['irs_checked'])
    assert entry['state'] == 'OH', f'{name}: only Ohio town pages carry local causes'
    for key in ('url', 'volunteer_url'):
        if entry.get(key):
            assert entry[key].startswith('https://'), f'{name}: {key} is https'
    assert all(s.startswith('https://') for s in entry.get('sources') or []), f'{name}: sources are https'
    assert len(entry['summary']) <= 320, f'{name}: summary stays short'
    for town in entry['towns']:
        slug = re.sub(r'[^a-z0-9]+', '-', town.lower()).strip('-')
        slugs.setdefault(slug, []).append(entry)

for slug, entries in slugs.items():
    page = OHIO / slug / 'index.html'
    assert page.is_file(), f'the Ohio town page for {slug} exists'
    text = page.read_text(encoding='utf-8')
    m = re.search(r'<section id="local-causes".*?</section>', text, re.S)
    assert m, f'{slug}: the town page shows its local cause'
    section = m.group(0)
    for entry in entries:
        assert f'href="{entry["url"]}"' in section, f'{slug}: links {entry["name"]}'
        assert 'Registered 501(c)(3)' in section
    assert f'mailto:{bingo_local_causes.CONTACT}?subject=' in section, f'{slug}: introductions go through Find Bingo'
    assert section.count('<article') == len(entries), f'{slug}: one card per cause'
    # Causes sit after the listings, so the bingo stays first.
    assert text.index('id="listings"') < text.index('id="local-causes"'), f'{slug}: listings come first'

for page in OHIO.glob('*/index.html'):
    if page.parent.name not in slugs:
        assert 'id="local-causes"' not in page.read_text(encoding='utf-8'), f'{page.parent.name}: no cause section without a listed cause'

print(f'PASS: local causes on {", ".join(sorted(slugs))}.')
