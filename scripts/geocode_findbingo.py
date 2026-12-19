"""Street-address map points for Find Bingo's listings outside Ohio, from the U.S. Census Geocoder.

    python3 scripts/geocode_findbingo.py            # look up addresses not yet in the file
    python3 scripts/geocode_findbingo.py --all      # look up every address again

Reads the addresses as published in findbingo-site/data.json (venues and licensed groups) and writes
data/public/findbingo-geocodes.json in the same form as ohio-bingo-geocodes.json. Only the geocoder's own matches in the
listing's own state, within 80 miles of its ZIP code's point, are kept; an address it cannot match gets no point and is
listed under "unmatched" with the date tried. findbingo_site.py pins those listings on their street address and measures
distance from it; the others keep their ZIP code's point.
Runs in GitHub Actions (.github/workflows/geocode-findbingo.yml), because the geocoder is not reachable from every machine.
"""
import json, math, re, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from geocode_bingo import lookup  # noqa: E402  (the same batch call; it sends the state column it is given)

OUT = ROOT / 'data/public/findbingo-geocodes.json'
ADDRESS = re.compile(r'^(.*),\s*([^,]+),\s*([A-Z]{2})\s+(\d{5})(?:-\d{4})?\s*$')


def miles(a, b):
    r = math.radians
    h = math.sin(r(b[0] - a[0]) / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(r(b[1] - a[1]) / 2) ** 2
    return 7917.5 * math.asin(math.sqrt(h))


def main(argv):
    today = date.today().isoformat()
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    points, unmatched = ({}, {}) if '--all' in argv else (old.get('points', {}), old.get('unmatched', {}))
    data = json.loads((ROOT / 'findbingo-site/data.json').read_text())
    zips = json.loads((ROOT / 'findbingo-site/zips.json').read_text())
    rows = {r['address']: r for r in data['venues'] + data['licensed'] if r.get('address') and r.get('state') != 'OH'}
    need, malformed = [], []
    for a, r in sorted(rows.items()):
        if a in points:
            continue
        m = ADDRESS.match(a.strip())
        if m and m.group(3) == r['state']:
            need.append((a, m.group(1), m.group(2), m.group(4), m.group(3)))
        else:
            malformed.append(a)
    found = {}
    for st in sorted({x[4] for x in need}):
        found.update(lookup([(a, street, city, z) for a, street, city, z, s in need if s == st], state=st))
    for a, street, city, z, st in need:
        r = found.get(a)
        if r and len(r) > 5 and r[2] == 'Match' and r[5]:
            lon, lat = (float(x) for x in r[5].split(','))
            near = zips.get(rows[a].get('zip'))
            if (', ' + st + ',') in r[4] and (not near or miles(near, (lat, lon)) <= 80):
                points[a] = {'lat': round(lat, 6), 'lon': round(lon, 6), 'match': r[3], 'matched_address': r[4], 'geocoded_on': today}
                unmatched.pop(a, None)
                continue
        unmatched[a] = today
    for a in malformed:
        unmatched[a] = today
    keep = set(rows)
    out = {'source': 'U.S. Census Geocoder, Public_AR_Current benchmark (https://geocoding.geo.census.gov/geocoder/)',
           'note': 'Street-address points for Find Bingo listings outside Ohio. Listings without a point keep their ZIP code point.',
           'points': {a: points[a] for a in sorted(points) if a in keep},
           'unmatched': {a: unmatched[a] for a in sorted(unmatched) if a in keep and a not in points}}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(f'{len(out["points"])} of {len(rows)} addresses have a street-address point; {len(need)} looked up now; '
          f'{len(out["unmatched"])} unmatched ({len(malformed)} not in "street, town, ST ZIP" form).')


if __name__ == '__main__':
    main(sys.argv[1:])
