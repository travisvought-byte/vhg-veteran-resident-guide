#!/usr/bin/env python3
"""VA claims and appeals (guide.vethomeguard.org/va-claims-appeals.html): the page carries the three decision reviews with
their forms and deadlines, the Board's three dockets, the Court's 120 days and free help (never a paid consultant); every
source is an official https page (VA, eCFR, the Court), listed with the date read; the crisis lines sit low on the page;
every link inside the guide resolves; the page is in the sitemap, on every state guide's "What help do you need?" list,
and linked from the bad paper, MST, survivors, toxic exposure and disability advocacy pages.

Run: python3 tests/claims_appeals.py
"""
import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_claims_appeals as b  # noqa: E402

SLUG = b.SLUG
html = (ROOT / SLUG).read_text(encoding='utf-8')
main = html[html.index('<main'):html.index('</main>')]
words = unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', main)))

# One page, findable: its own title, description, canonical address and one heading.
assert html.count('<h1>') == 1, 'one heading'
assert f'<link rel="canonical" href="https://guide.vethomeguard.org/{SLUG}">' in html, 'canonical'
desc = re.search(r'<meta name="description" content="([^"]*)"', html)[1]
assert 50 <= len(desc) <= 170, 'description length ' + str(len(desc))
assert 'assets/analytics.js' in html, 'counts visits'
assert 'Report a problem with this page' in html and 'mailto:travis@vethomeguard.org' in html, 'report path'

# The facts a veteran comes for, as the official pages state them.
for fact in ['VA Form 21-0966', 'you have 1 year to complete and file the claim', 'VA Form 21-526EZ',
             'You have up to 1 year from the date VA receives your claim to turn in evidence',
             'VA Form 20-0995', 'VA Form 20-0996', 'VA Form 10182',
             'within 1 year of the date on your decision letter', 'For a contested claim the limit is 60 days',
             'Direct Review', 'Evidence Submission', 'Hearing', 'within 90 days of the date the Board receives your request',
             'within 120 days of the date the Board decision was mailed', '$50 filing fee', 'The Court does not take new evidence',
             'Informal conference', 'duty-to-assist error', 'continuously pursue', 'February 19, 2019',
             'always free', 'Do not pay ANYONE to help you file an initial claim for benefits.', 'claim sharks']:
    assert fact in words, 'the page says: ' + fact
for section in ['file', 'help', 'reviews', 'which', 'supplemental', 'hlr', 'board', 'after-board', 'effective-date', 'related', 'sources']:
    assert f'id="{section}"' in main, 'section ' + section
# Free help only: the guide's own county office pages and claims view, and VA's accredited-representative search.
for href in ['counties/', './?view=claims#directory', b.FIND_REP]:
    assert f'href="{href}"' in main, 'free help links ' + href
assert not re.search(r'consultant[^.]*(recommend|hire)', words, re.I), 'never recommends a paid claim consultant'

# Every source is an official https page, listed under Sources with the date it was read.
primary = ('va.gov', 'ecfr.gov', 'uscourts.cavc.gov')
sources = main[main.index('id="sources"'):]
assert b.CHECKED in sources, 'sources give the date read'
for label, url in b.SOURCES:
    host = urlsplit(url).netloc
    assert urlsplit(url).scheme == 'https' and any(host == d or host.endswith('.' + d) for d in primary), url
    assert f'href="{url}"' in sources.replace('&amp;', '&'), 'cites ' + url
# Every outside link in the body goes to an official page, or to the sister guide's Social Security disability page.
for url in re.findall(r'href="(https?://[^"]+)"', main):
    host = urlsplit(unescape(url)).netloc
    assert any(host == d or host.endswith('.' + d) for d in primary) or url == b.MOBILITY_SSDI, 'outside link ' + url

# The crisis lines are with the page's resources near the end, never a banner at the top.
assert 'id="urgent-lines"' in main and 'tel:988' in main and main.index('id="urgent-lines"') > len(main) // 2, 'crisis lines low on the page'
assert 'id="urgent-help"' not in html, 'no crisis banner'

# Every link inside the guide resolves to a file, and every #anchor to an id on its page.
for href in set(re.findall(r'href="([^"]+)"', html)):
    href = unescape(href)
    if re.match(r'(https?:|mailto:|tel:|sms:)', href):
        continue
    target, _, anchor = href.partition('#')
    target = target.split('?')[0]
    if target in ('', './'):
        file = SLUG if target == '' else 'index.html'
    else:
        file = target + ('index.html' if target.endswith('/') else '')
    assert (ROOT / file).is_file(), 'missing page ' + href
    if anchor:
        assert f'id="{anchor}"' in (ROOT / file).read_text(encoding='utf-8'), 'missing anchor ' + href

# Listed: the sitemap, every state guide's needs list, and a plain line on the related pages.
assert f'<loc>https://guide.vethomeguard.org/{SLUG}</loc>' in (ROOT / 'sitemap.xml').read_text(), 'in the sitemap'
registry = json.loads((ROOT / 'states/registry.json').read_text())
for s in registry:
    page = 'index.html' if s.get('base') else s['page']
    text = (ROOT / page).read_text(encoding='utf-8')
    assert f'<a class="bingo-card" href="{SLUG}">' in text, page + ' lists the claims and appeals page'
for page, href in [('bad-paper/index.html', '../' + SLUG), ('mst.html', SLUG), ('survivors.html', SLUG + '#reviews'),
                   ('toxic-exposure.html', SLUG + '#supplemental'), ('disability-advocacy.html', SLUG)]:
    assert f'href="{href}"' in (ROOT / page).read_text(encoding='utf-8'), page + ' links to ' + href
assert '.quick-links .bingo-card[href="va-claims-appeals.html"] strong::before{--icon:' in (ROOT / 'assets/unified.css').read_text(), 'card symbol'
print(f'PASS claims and appeals: {len(b.SOURCES)} official sources, three reviews with forms and deadlines, linked from '
      f'{len(registry)} state guides, the sitemap and five related pages.')
