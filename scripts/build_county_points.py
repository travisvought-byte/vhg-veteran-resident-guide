#!/usr/bin/env python3
"""An approximate middle point for every county the guide has a page for, from the ZIP file it already uses.

The county pages list the VA medical center, clinics, Vet Center, benefits office and veterans cemetery nearest the
county (scripts/build_county_pages.py), so each county needs one point to measure from. The guide's ZIP coordinates
(data/public/us-zip-centroids.json) come from GeoNames via Midwire free_zipcode_data, and that same file names the
county of every ZIP code. A county's point here is the plain average of its ZIP code centers: approximate, pulled
toward where the ZIP codes are (towns), and used only for "about N miles, straight line" on a county page.

    python3 scripts/build_county_points.py all_us_zipcodes.csv

The CSV must be the exact file recorded in data/public/us-zip-centroids-source.json (same SHA-256); the script
refuses any other. A county with no ZIP code in the file gets no point and is listed under "missing". Output: data/public/us-county-points.json. Do not edit it by hand.
"""
import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/public/us-county-points.json'
SOURCE = ROOT / 'data/public/us-zip-centroids-source.json'

# Counties the ZIP file names differently, or that were created or split after its county names were set.
# Each maps to how the ZIP file finds it: ('county', NAME) for a county name in the file, ('city', NAME) for the ZIP
# codes of one town in that state when the file files the county's ZIP codes under a neighbor.
ALIASES = {
    ('SD', 'Oglala Lakota'): ('county', 'SHANNON'),            # renamed from Shannon County in 2015
    ('AK', 'Kusilvak Census Area'): ('county', 'WADE HAMPTON'),  # renamed in 2015
    ('AK', 'Prince of Wales-Hyder Census Area'): ('county', 'PRINCE WALES KETCHIKAN'),
    # Split from older areas; each takes the older area's point, which covers it (approximate).
    ('AK', 'Chugach Census Area'): ('county', 'VALDEZ CORDOVA'),
    ('AK', 'Copper River Census Area'): ('county', 'VALDEZ CORDOVA'),
    ('AK', 'Hoonah-Angoon Census Area'): ('county', 'SKAGWAY HOONAH ANGOON'),
    ('AK', 'Skagway Municipality'): ('city', 'SKAGWAY'),
    ('AK', 'Petersburg Borough'): ('city', 'PETERSBURG'),
    ('AK', 'Wrangell City and Borough'): ('city', 'WRANGELL'),
    ('VA', 'Bristol City'): ('county', 'BRISTOL'),
    ('VA', 'Salem City'): ('county', 'SALEM'),
    ('VA', 'Radford City'): ('city', 'RADFORD'),
    ('CO', 'Broomfield'): ('city', 'BROOMFIELD'),              # formed in 2001
    ('HI', 'Kalawao'): ('city', 'KALAUPAPA'),
    ('DC', 'District of Columbia'): ('county', 'DISTRICT OF COLUMBIA'),
}


def key(name):
    """ZIP-file spelling: upper case, Saint for St., no accents or punctuation, no County/Parish/Borough suffix."""
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().upper().replace('’', "'")
    s = re.sub(r'\bSTE\.?\s', 'SAINTE ', s)
    s = re.sub(r'\bST\.?\s', 'SAINT ', s)
    s = re.sub(r'\b(COUNTY|PARISH|BOROUGH|CENSUS AREA|CITY AND BOROUGH|MUNICIPALITY)\b', '', s)
    return re.sub(r'[^A-Z0-9]', '', s)


def miles(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def trimmed(found, limit):
    """Drop ZIP points far from the county's median point: the source has a few rows with a flipped or mistyped
    coordinate (one Montrose, Colorado ZIP sits at longitude +107.83)."""
    mid = (statistics.median(x for x, _ in found), statistics.median(y for _, y in found))
    return [pt for pt in found if miles(pt, mid) <= limit] or found


def main():
    p = argparse.ArgumentParser()
    p.add_argument('csv', type=Path)
    args = p.parse_args()
    meta = json.loads(SOURCE.read_text())
    digest = hashlib.sha256(args.csv.read_bytes()).hexdigest()
    if digest != meta['source_sha256']:
        raise SystemExit(f'{args.csv}: SHA-256 {digest} is not the recorded source {meta["source_sha256"]}')
    by_county, by_city = defaultdict(list), defaultdict(list)
    for r in csv.DictReader(args.csv.open()):
        try:
            lat, lon = float(r['lat']), float(r['lon'])
        except ValueError:
            continue
        if not (lat or lon):
            continue
        by_county[(r['state'], key(r['county']))].append((lat, lon))
        by_city[(r['state'], r['city'].upper())].append((lat, lon))
    points, missing = {}, []
    for state in json.loads((ROOT / 'states/registry.json').read_text()):
        code = state['code']
        for rec in json.loads((ROOT / state['offices']).read_text()):
            name = rec['county']
            how, value = ALIASES.get((code, name), ('county', name))
            found = by_city.get((code, value)) if how == 'city' else by_county.get((code, key(value)))
            if not found:
                missing.append(f'{code} {name}')
                continue
            found = trimmed(found, 500 if code == 'AK' else 150)
            lat = sum(x for x, _ in found) / len(found)
            lon = sum(y for _, y in found) / len(found)
            points.setdefault(code, {})[name] = [round(lat, 4), round(lon, 4), len(found)]
    OUT.write_text(json.dumps({
        'about': 'Approximate middle point of each county on the guide: the average of the ZIP code centers the source '
                 'file assigns to that county. Used only for straight-line distances to VA locations on county pages. '
                 'Generated by scripts/build_county_points.py; do not edit by hand.',
        'source': {k: meta[k] for k in ('source_url', 'source_sha256', 'source_commit', 'license', 'original_provider')},
        'method': 'Mean of ZIP centroids per county (lat, lon, ZIP count), leaving out any more than 150 miles (500 in Alaska) from the county median, which are source errors. A few renamed, split or newer areas use the '
                  'older area or the ZIP codes of one town in them; see ALIASES in the script.',
        'points': points,
        # Counties with no ZIP code of their own in the source (Miller County, Georgia: its ZIP code is missing).
        # Their pages list no nearest VA locations rather than borrow a neighbor's point.
        'missing': missing,
    }, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n')
    print('County points:', sum(len(v) for v in points.values()), '· no point:', ', '.join(missing) or 'none')


if __name__ == '__main__':
    main()
