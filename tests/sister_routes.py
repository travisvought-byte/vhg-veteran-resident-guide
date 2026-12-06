"""In-body links to the sister guide that fits who the reader is (scripts/sister_routes.py).

Checks the built pages: every state guide links its own state on Mobility Talk, Nina's Map, Yoga Mom Talk and Earth
Rules' support group finder (whose veterans section is in the crisis and urgent lines);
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

# Every state guide page: one line, with the same state on all three sister guides.
for s in states:
    html = (ROOT / s['page']).read_text()
    assert html.count('id="sister-guides-link"') == 1, s['page']
    if s.get('territory'):
        # A U.S. territory: Mobility Talk only (Nina's Map and Yoga Mom Talk have no territory pages), plus its
        # Spanish page for Puerto Rico.
        wants = [sr.mobility_state(s['name'])] + ([sr.MOBILITY_SPANISH[s['code']]] if s['code'] in sr.MOBILITY_SPANISH else [])
        line = html.split('id="sister-guides-link"')[1].split('</p>')[0]
        assert 'ninas-map.com' not in line and 'yogamomtalk.com' not in line and 'abuseofoffice.org' not in line, s['page']
        assert 'earthrules.org' not in line, (s['page'], 'the support group finder has no territory pages')
    else:
        wants = [sr.mobility_state(s['name']), sr.nina_state(s['name']), sr.ymt_state(s['code']),
                 sr.aoo_family_state(s['name']), sr.support_groups_state(s['name'])]
    for want in wants:
        assert f'href="{want}"' in html, (s['page'], want)
    line = html.split('id="sister-guides-link"')[1]
    assert line.index('</p>') < line.index('id="county-start"'), (s['page'], 'in the body, before the county picker')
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
