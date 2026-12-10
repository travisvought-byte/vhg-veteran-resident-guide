"""In-body links to the sister guide that fits who the reader is (scripts/sister_routes.py).

Checks the built pages: every state guide ends with the shared list of the same state on every other guide
(scripts/family_states.py), territories link Mobility Talk, and every state page links Earth Rules' support group
finder's veterans section in the crisis and urgent lines;
the tribal veterans service officer pages link Nina's Map; disability programs link Mobility Talk; the MST and
survivors pages link Yoga Mom Talk; and the rules that pick a line stay narrow (Pueblo County is not a tribe).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_opportunities as bo  # noqa: E402
import sister_routes as sr  # noqa: E402

states = json.loads((ROOT / 'states/registry.json').read_text())
assert sr.state_slug('District of Columbia') == 'district-of-columbia' and sr.state_slug('New York') == 'new-york'
assert sr.mobility_state('U.S. Virgin Islands') == 'https://mobilitytalk.org/states/u-s-virgin-islands.html'
assert sr.aoo_family_state('District of Columbia') == 'https://abuseofoffice.org/family-court-guide/district-of-columbia.html'
assert sr.support_groups_state('West Virginia') == 'https://earthrules.org/help-groups/west-virginia.html'

# Every state guide page of the 50 states and D.C.: the shared "More for <State> from our other free guides" list
# (scripts/family_states.py), once, near the end of the main content, with the same state on every other guide. The
# five territories keep their one in-body line to Mobility Talk (the other guides have no territory pages).
import family_states  # noqa: E402
for s in states:
    html = (ROOT / s['page']).read_text()
    if s.get('territory'):
        assert html.count('id="sister-guides-link"') == 1 and '<!--family-states-->' not in html, s['page']
        wants = [sr.mobility_state(s['name'])] + ([sr.MOBILITY_SPANISH[s['code']]] if s['code'] in sr.MOBILITY_SPANISH else [])
        line = html.split('id="sister-guides-link"')[1].split('</p>')[0]
        assert 'ninas-map.com' not in line and 'yogamomtalk.com' not in line and 'abuseofoffice.org' not in line, s['page']
        assert 'earthrules.org' not in line, (s['page'], 'the support group finder has no territory pages')
        for want in wants:
            assert f'href="{want}"' in html, (s['page'], want)
        line = html.split('id="sister-guides-link"')[1]
        assert line.index('</p>') < line.index('id="county-start"'), (s['page'], 'in the body, before the county picker')
    else:
        assert 'id="sister-guides-link"' not in html, (s['page'], 'replaced by the shared list')
        assert html.count('<!--family-states-->') == 1 and html.count('<!--/family-states-->') == 1, s['page']
        block = html.split('<!--family-states-->')[1].split('<!--/family-states-->')[0]
        assert f'More for {s["name"]} from our other free guides' in block, s['page']
        hrefs = re.findall(r'href="([^"]+)"', block)
        want = [url for _k, _g, _l, _w, url in family_states.state_links(s['code'], s['name'], sr.state_slug(s['name']), ('vets',))]
        assert hrefs == want and len(hrefs) == 10, (s['page'], hrefs)
        for url in (sr.mobility_state(s['name']), sr.nina_state(s['name']), sr.ymt_state(s['code']),
                    sr.aoo_family_state(s['name']), sr.support_groups_state(s['name'])):
            assert url in hrefs, (s['page'], url)
        assert 'guide.vethomeguard.org' not in block, (s['page'], 'the guide does not list itself')
        main = html.split('<main')[1]
        assert main.index('<!--family-states-->') > main.index('id="urgent-help"'), (s['page'], 'near the end, not at the top')
        assert main.index('<!--/family-states-->') < main.index('<section id="email-signup"') < main.index('<footer'), s['page']
    # Every state page, territories included: the support group finder's veterans section, in the crisis and urgent lines.
    urgent = re.search(r'<section id="urgent-help".*?</section>', html, re.S).group(0)
    assert f'href="{sr.SUPPORT_GROUPS_HUB}"' in urgent and html.count(sr.SUPPORT_GROUPS_HUB) == 1, (s['page'], 'support groups hub')

# Veteran program pages: the line for who the program serves, matched to its state.
groups = bo.load()
registry = {s['code']: s for s in states}
seen = {'mob': 0, 'nina': 0}
for key, rows in groups.items():
    state = None if key == 'national' else registry[key]
    folder = 'us' if key == 'national' else key.lower()
    for r in rows:
        html = (ROOT / bo.FOLDER / folder / f'{bo.short_id(r)}.html').read_text()
        block = re.search(r'<section id="sister-help".*?</section>', html, re.S)
        want_mob, want_nina = sr.disability(r), sr.native(r)
        assert bool(block) == bool(want_mob or want_nina or (sr.cannabis(r) and state) or sr.ohio_court(r, state)), r['id']
        if want_mob:
            seen['mob'] += 1
            href = sr.mobility_state(state['name']) if state else sr.MOBILITY + 'states/'
            assert f'href="{href}"' in block.group(0), (r['id'], href)
        if want_nina:
            seen['nina'] += 1
            assert f'href="{sr.nina_state(state["name"])}"' in block.group(0), r['id']
        if block:
            main = html.split('<main')[1]
            assert main.index('id="sister-help"') > main.index('<dl>'), (r['id'], 'after the program, not a banner at the top')

for path in ('mn/tribal-veterans-service-officers', 'nd/county-tribal-veterans-service-officers', 'nm/dvs-tribal-liaison',
             'or/tribal-veterans-program', 'sd/county-tribal-vsos'):
    assert 'https://ninas-map.com/states/' in (ROOT / bo.FOLDER / f'{path}.html').read_text(), path
assert 'ninas-map.com' not in (ROOT / bo.FOLDER / 'co/vag-pueblo-county.html').read_text().split('<!--related-->')[0], 'Pueblo County is a place'
assert seen['mob'] > 500 and seen['nina'] >= 30, seen

# Topic pages: Yoga Mom Talk for women veterans and moms (MST) and for parents raising children after a loss.
mst = (ROOT / 'mst.html').read_text()
survivors = (ROOT / 'survivors.html').read_text()
assert 'id="women"' in mst and 'href="https://www.yogamomtalk.com/help.html#housing"' in mst
assert 'id="parents"' in survivors and 'href="https://www.yogamomtalk.com/help.html#military"' in survivors
assert 'href="https://www.yogamomtalk.com/kinship.html"' in survivors
print('sister routes ok:', len(states), 'state pages,', seen['mob'], 'disability and', seen['nina'], 'Native program pages')

# Find Bingo state pages (findbingo.org/<state>/, and the Ohio finder at /ohio/): the same shared list, leaving out
# Find Bingo itself, after the sources and before the other-states menu; the guide copy and the live copy match.
import findbingo_site as fs  # noqa: E402
for code, name in fs.STATES.items():
    slug = fs.SLUGS[code]
    want = [url for _k, _g, _l, _w, url in family_states.state_links(code, name, slug, ('bingo',))]
    paths = ['bingo-site/findbingo/ohio/index.html'] if code == 'OH' else [f'findbingo-site/{slug}/index.html', f'bingo-site/findbingo/{slug}/index.html']
    for path in paths:
        html = (ROOT / path).read_text()
        assert html.count('<!--family-states-->') == 1, path
        block = html.split('<!--family-states-->')[1].split('<!--/family-states-->')[0]
        assert re.findall(r'href="([^"]+)"', block) == want and 'findbingo.org' not in block, path
        main = html.split('<main')[1]
        assert main.index('<!--/family-states-->') < main.index('</main>'), path
        if code != 'OH':
            assert main.index('id="about"') < main.index('<!--family-states-->') < main.index('class="states"'), path
