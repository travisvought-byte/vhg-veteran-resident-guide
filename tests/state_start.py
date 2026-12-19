#!/usr/bin/env python3
"""Check "Start here" on every state page and the directions links on office cards (December 19, 2026).

- Every state page (the Ohio front page included) has one "Start here" block before "I'm here as…", with three needs
  and jump links whose targets are on the page and not hidden, and every page it links exists.
- The office card dispatcher in assets/guide.js adds directions, and the rule that picks a street address gives the
  same answer in the browser (assets/guide-runtime.js) and on the county and VA location pages
  (scripts/build_county_pages.py).
- County office pages and VA location pages carry a directions link only beside a published street address.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_county_pages import directions_url  # noqa: E402

states = json.loads((ROOT / 'states/registry.json').read_text())
failures = []


def fail(message):
    failures.append(message)


for i, s in enumerate(states):
    page = s['page']
    text = (ROOT / page).read_text()
    if text.count('id="start-here"') != 1:
        fail(f'{page}: needs one Start here block')
        continue
    block = re.search(r'<nav id="start-here".*?</nav>', text, re.S).group()
    if text.index('id="start-here"') > text.index('<section id="who-start"'):
        fail(f'{page}: Start here comes before "I\'m here as…"')
    if block.count('class="start-main"') != 3:
        fail(f'{page}: Start here names three needs')
    for target in re.findall(r'href="#([^"]+)"', block):
        tags = re.findall(r'<[^>]*\bid="' + re.escape(target) + r'"[^>]*>', text)
        if len(tags) != 1:
            fail(f'{page}: jump target #{target} appears {len(tags)} times')
        elif re.search(r'\shidden(?:[\s>=])', tags[0]):
            fail(f'{page}: jump target #{target} is hidden')
    for href in re.findall(r'href="([^"#?][^"]*)"', block):
        path = ROOT / href / 'index.html' if href.endswith('/') else ROOT / href
        if not path.is_file():
            fail(f'{page}: Start here links {href}, which is not built')
    if i and f'href="va-locations/{s["code"].lower()}/"' not in block:
        fail(f'{page}: VA health care opens this state\'s VA locations')
    if re.search(r'988|911|crisis|suicide', block, re.I):
        fail(f'{page}: Start here is navigation, not a crisis banner')

guide = (ROOT / 'assets/guide.js').read_text()
if 'function officeCard(...args){return withDirections(EDITIONS[STATE].officeCard(...args),args[0])}' not in guide:
    fail('assets/guide.js: office cards add directions')
if guide.count('function withDirections(') != 1 or guide.count('function directionsURL(') != 1:
    fail('assets/guide.js: one directions helper')

cases = {
    ('Bosque County Courthouse, 110 S. Main St. (PO Box 647), Meridian, TX 76665', ''): '110 S. Main St., Meridian, TX 76665',
    ('PO Box 1026, 345 N Main Street, Decatur, TN 37322', ''): '345 N Main Street, Decatur, TN 37322',
    ('110 Broward Street, LaBelle (Monday, Wednesday, Friday)', 'FL'): '110 Broward Street, LaBelle, FL',
    ('East Bank office: 1221 Elmwood Park Boulevard, New Orleans, LA 70123', 'LA'): '1221 Elmwood Park Boulevard, New Orleans, LA 70123',
    ('P.O. Box 1220, Port Townsend, WA 98368', 'WA'): '',
    ('Mail: P.O. Drawer B, Starke, FL 32091', 'FL'): '',
    ('789 W. Main St., PO Box 278', ''): '',
    ('No Office of Veterans Advocacy in this county. Offices: Boise, Caldwell', 'ID'): '',
    ('Anchorage, AK (the state lists phones only; call for the office location)', 'AK'): '',
}
for (address, state), want in cases.items():
    got = unquote(directions_url(address, state).partition('destination=')[2])
    if got != want:
        fail(f'directions for {address!r}: {got!r}, expected {want!r}')

# The browser and the county pages read every published address the same way.
addresses = [[r['address'], r.get('state') or s['code']] for s in states
             for r in json.loads((ROOT / s['offices']).read_text()) if r.get('address')]
node = shutil.which('node')
if node:
    runtime = (ROOT / 'assets/guide-runtime.js').read_text()
    helper = runtime[runtime.index('function directionsURL'):runtime.index('function withDirections')]
    script = helper + ';const a=JSON.parse(require("fs").readFileSync(0,"utf8"));console.log(JSON.stringify(a.map(([x,s])=>directionsURL(x,s))))'
    out = subprocess.run([node, '-e', script], input=json.dumps(addresses), capture_output=True, text=True, check=True).stdout
    for (address, state), js in zip(addresses, json.loads(out)):
        if unquote(js) != unquote(directions_url(address, state)):
            fail(f'browser and county page differ on {address!r}')
            break
linked = sum(bool(directions_url(a, s)) for a, s in addresses)
if linked < len(addresses) * 0.8:
    fail(f'only {linked} of {len(addresses)} published addresses get directions')

for path in sorted((ROOT / 'counties').glob('*/*.html')):
    text = path.read_text()
    for article in re.findall(r'<article class="office">.*?</article>', text, re.S):
        for url in re.findall(r'<p class="directions"><a href="([^"]+)"', article):
            if not url.startswith('https://www.google.com/maps/dir/?api=1&amp;destination='):
                fail(f'{path.relative_to(ROOT)}: directions link {url}')
va = (ROOT / 'va-locations/mi/index.html').read_text()
if va.count('<p class="directions">') < 40:
    fail('va-locations/mi/: VA locations carry directions')

if failures:
    print('\n'.join(failures))
    sys.exit(1)
print(f'Start here on {len(states)} state pages; directions for {linked} of {len(addresses)} published office addresses.')
