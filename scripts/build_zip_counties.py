#!/usr/bin/env python3
"""Write the ZIP code table behind the guide's "Type your ZIP code" box (December 19, 2026).

Source: U.S. Census Bureau, 2020 ZCTA to County Relationship File
(https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt).
Each ZIP Code Tabulation Area goes to the county that holds most of its land. That reduction was made by the sister
guide Yoga Mom Talk (travisvought-byte/Ohiomom, scripts/county_data.py, November 16, 2026) and carried into Mobility
Talk (travisvought-byte/mobility, scripts/build_zip_counties.py, files data/zip/z<digit>.json). This script reads
Mobility Talk's files from a checkout, so all three guides answer a ZIP code the same way:

    python3 scripts/build_zip_counties.py ../mobility

Output: data/public/zip-county/z<first digit>.json,
{"asof", "source", "via", "c": [["OH", "Morrow"], ["CT", null], ...], "z": {"43334": index}}.
The county name is the one this guide's state page uses (its county veterans office list, aliases included), so the
page can open that county's first local contact. A ZIP whose county the state page names differently, or whose state
page lists regions instead of counties, keeps its state and no county: the visitor still lands on the right state page.
A ZIP Code Tabulation Area is the Census Bureau's version of a ZIP code; a few post-office-box-only ZIP codes are not in
it, and the page then asks for the state instead. Nothing here is an address, and the page sends no ZIP code anywhere.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from state_registry import load_counties, load_registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/public/zip-county'
SOURCE = 'https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt'
SUFFIX = re.compile(r'\s+(County|Parish|City and Borough|Borough|Census Area|Municipality|Municipio|Planning Region)$', re.I)


def nk(s):
    s = SUFFIX.sub('', s.strip()).lower().replace('saint ', 'st. ').replace('sainte ', 'ste. ')
    return re.sub(r'[^a-z0-9]', '', s)


def guide_counties():
    """{state: {normalized name: the name the state page uses}} from each state's county office list."""
    out = {}
    for state in load_registry(ROOT):
        idx = {}
        for c in load_counties(ROOT, state):
            for name in [c['county']] + list(c.get('county_aliases') or []):
                idx.setdefault(nk(name), c['county'])
        out[state['code']] = idx
    return out


def main(src):
    src = Path(src) / 'data' / 'zip'
    ours = guide_counties()
    OUT.mkdir(parents=True, exist_ok=True)
    total = matched = 0
    unmatched = {}
    for f in sorted(src.glob('z[0-9].json')):
        d = json.loads(f.read_text())
        pairs, index, table = [], {}, {}
        for z, i in sorted(d['z'].items()):
            st, _, county = d['c'][i].partition('|')
            if st not in ours:
                continue  # not a state or territory this guide has a page for
            name = ours[st].get(nk(county)) if county else None
            total += 1
            if name:
                matched += 1
            elif county:
                unmatched.setdefault(st, set()).add(county)
            key = (st, name)
            if key not in index:
                index[key] = len(pairs)
                pairs.append([st, name])
            table[z] = index[key]
        out = {'asof': d.get('asof', ''), 'source': SOURCE, 'via': 'Yoga Mom Talk and Mobility Talk (travisvought-byte/Ohiomom, travisvought-byte/mobility)',
               'c': pairs, 'z': table}
        (OUT / f.name).write_text(json.dumps(out, separators=(',', ':'), ensure_ascii=False) + '\n')
    print(f'{total} ZIP codes, {matched} matched to a county on the state page')
    for st, names in sorted(unmatched.items()):
        print(' ', st, len(names), 'county names not on the state page:', ', '.join(sorted(names)[:6]))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '../mobility')
