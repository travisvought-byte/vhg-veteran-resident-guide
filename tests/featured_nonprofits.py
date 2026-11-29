#!/usr/bin/env python3
"""Highlighted local nonprofits: data/featured-nonprofits.json is well formed, only confirmed registered 501(c)(3)
entries render, cards are accessible (a heading, a list, link text that names the organization, data escaped), and
every county page and state guide page carries exactly one ask line, at the bottom of its main content."""
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import featured_nonprofits as fn  # noqa: E402

data = json.loads((ROOT / fn.DATA).read_text(encoding='utf-8'))
assert set(data) == {'_how', 'entries'}, 'documented shape'
for word in ('501(c)(3)', 'Tax Exempt Organization Search', 'confirmed', 'No fees or prices'):
    assert word in data['_how'], ('_how names the rule', word)
states = {s['code'].upper(): s for s in json.loads((ROOT / 'states/registry.json').read_text())}
for x in data['entries']:
    for key in fn.KEYS:
        assert str(x.get(key) or '').strip(), (x.get('name'), 'missing ' + key)
    assert 'county' in x, (x['name'], 'county is a name or null')
    assert re.fullmatch(r'\d{2}-\d{7}', x['ein']), (x['name'], 'EIN as NN-NNNNNNN')
    assert x['state'].upper() in states, (x['name'], x['state'])
    assert urlsplit(x['url']).scheme == 'https', (x['name'], 'https url')
    assert '<' not in x['summary'] and len(x['summary']) <= 300, (x['name'], 'summary is short plain text')
    for key in ('irs_checked', 'confirmed'):
        assert date.fromisoformat(x[key]) <= date.today(), (x['name'], key)
    if x['county']:
        offices = json.loads((ROOT / states[x['state'].upper()]['offices']).read_text())
        assert fn.county_key(x['county']) in {fn.county_key(r['county']) for r in offices}, (x['name'], x['county'])

# Rendering, on a made-up entry so the test never depends on who is listed.
sample = {'name': 'Sample Neighbors & Friends', 'ein': '00-0000000', 'state': 'OH', 'county': 'Delaware',
          'city': 'Delaware', 'url': 'https://example.org/', 'summary': 'Rides <b>and</b> visits.',
          'irs_checked': '2026-11-29', 'confirmed': '2026-11-29', 'status': 'confirmed'}
empty = fn.block([], 'Delaware County')
assert empty == fn.ask_line('Delaware County') and '<h2' not in empty and '<section' not in empty, 'empty: one plain line only'
assert 'doing good work in Delaware County? <a href="' + fn.ASK_URL + '">Ask to be highlighted here</a>.' in empty
html = fn.block([sample], 'Delaware County')
assert html.count('<h2') == 1 and html.count('<ul') == 1 and html.count('<li>') == 1, 'a heading and a list'
assert '>Sample Neighbors &amp; Friends</a></h3>' in html, 'link text names the organization'
assert '&lt;b&gt;' in html and '<b>' not in html, 'data is escaped'
assert 'Registered 501(c)(3)' in html and html.endswith(fn.ask_line('Delaware County') + '</section>'), 'ask line under the cards'

# Only confirmed entries with an EIN, IRS check date and confirmation date load; state-level entries key on None.
tmp = ROOT / 'tests' / '.tmp-featured'
(tmp / 'data').mkdir(parents=True, exist_ok=True)
rows = [sample, dict(sample, name='Pending', status='pending'), dict(sample, name='No EIN', ein=''),
        dict(sample, name='No IRS check', irs_checked=None), dict(sample, name='Unconfirmed', confirmed=''),
        dict(sample, name='Statewide', county=None)]
(tmp / fn.DATA).write_text(json.dumps({'_how': '', 'entries': rows}))
try:
    loaded = fn.load(tmp)
finally:
    (tmp / fn.DATA).unlink()
    (tmp / 'data').rmdir()
    tmp.rmdir()
assert {k: [x['name'] for x in v] for k, v in loaded.items()} == {
    ('OH', 'delaware'): ['Sample Neighbors & Friends'], ('OH', None): ['Statewide']}, loaded

# The committed pages carry the slot: one ask line each, after everything else in the main content.
county_pages = [p for p in (ROOT / 'counties').glob('*/*.html') if p.name != 'index.html']
state_pages = [ROOT / s['page'] for s in states.values()]
confirmed = fn.load()
for p in county_pages + state_pages:
    text = p.read_text(encoding='utf-8')
    assert text.count('id="featured-nonprofits-ask"') == 1, (p, 'one ask line')
    assert fn.ASK_URL in text, p
    ask = text.index('id="featured-nonprofits-ask"')
    assert ask > text.index('<main'), (p, 'inside main, never the header')
    if p in state_pages:
        assert ask < text.index('<section id="email-signup"') and ask > text.index('<section id="staff-guide"'), (p, 'near the bottom')
    else:
        assert re.match(r'[^<]*<a [^>]*>Ask to be highlighted here</a>\.</p>(</section>)?</main>', text[text.index('>', ask) + 1:]), (p, 'last in main')
shown = sum(len(v) for v in confirmed.values())
assert sum(p.read_text(encoding='utf-8').count('Registered 501(c)(3)</p>') for p in county_pages + state_pages) >= shown
print('Featured nonprofits OK:', len(data['entries']), 'entries,', shown, 'confirmed;', len(county_pages), 'county pages,',
      len(state_pages), 'state pages')
