"""Street-address map points for the Ohio bingo finder, from the U.S. Census Geocoder.

    python3 scripts/geocode_bingo.py            # look up addresses not yet in the file
    python3 scripts/geocode_bingo.py --all      # look up every address again

Writes data/public/ohio-bingo-geocodes.json: {address as listed: {lat, lon, match, matched_address, geocoded_on}}.
Only the geocoder's own matches are kept, so a pin always sits on the street address the listing gives. An address
the geocoder cannot match gets no pin (it stays in the list), and is recorded under "unmatched" with the date tried.
The pages (bingo_edition.py, findbingo_site.py) read this file; they never fall back to the middle of a ZIP code.
Runs in GitHub Actions (.github/workflows/geocode-bingo.yml), because the geocoder is not reachable from every machine.
"""
import csv, io, json, re, subprocess, sys, tempfile, time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from bingo_edition import ohio_records  # noqa: E402

OUT = ROOT / 'data/public/ohio-bingo-geocodes.json'
ADDRESS = re.compile(r'^(.*),\s*([^,]+),\s*OH\s+(\d{5})(?:-\d{4})?\s*$')
BATCH = 'https://geocoding.geo.census.gov/geocoder/locations/addressbatch'


def parts(address):
    m = ADDRESS.match(address.strip())
    return m.groups() if m else None


def lookup(rows, state='OH'):
    """rows: [(key, street, city, zip)] in one state -> {key: census result row}."""
    found = {}
    for start in range(0, len(rows), 500):
        part = rows[start:start + 500]
        with tempfile.NamedTemporaryFile('w', suffix='.csv', newline='') as f:
            csv.writer(f).writerows([i, street, city, state, z] for i, (_, street, city, z) in enumerate(part))
            f.flush()
            for attempt in range(4):
                try:
                    text = subprocess.run(['curl', '-sS', '-m', '300', '-F', f'addressFile=@{f.name}',
                                           '-F', 'benchmark=Public_AR_Current', BATCH],
                                          capture_output=True, text=True, check=True).stdout
                    result = list(csv.reader(io.StringIO(text)))
                    if result and len(result[0]) >= 3:
                        break
                except subprocess.CalledProcessError:
                    pass
                time.sleep(5 * (attempt + 1))
            else:
                raise SystemExit('The Census geocoder did not answer; nothing was written.')
        for r in result:
            if r and r[0].isdigit():
                found[part[int(r[0])][0]] = r
    return found


def main(argv):
    today = date.today().isoformat()
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    points, unmatched = ({}, {}) if '--all' in argv else (old.get('points', {}), old.get('unmatched', {}))
    records, _ = ohio_records(ROOT)
    addresses = sorted({r['address'] for r in records if r.get('address')})
    need, malformed = [], []
    for a in addresses:
        if a in points:
            continue
        p = parts(a)
        if p:
            need.append((a, *p))
        else:
            malformed.append(a)
    found = lookup(need) if need else {}
    for a, *_ in need:
        r = found.get(a)
        # Result row: id, input, Match/No_Match/Tie, Exact/Non_Exact, matched address, "lon,lat", tiger id, side
        if r and len(r) > 5 and r[2] == 'Match' and r[5]:
            lon, lat = (float(x) for x in r[5].split(','))
            if 38 <= lat <= 42.5 and -85 <= lon <= -80.3:
                points[a] = {'lat': round(lat, 6), 'lon': round(lon, 6), 'match': r[3], 'matched_address': r[4], 'geocoded_on': today}
                unmatched.pop(a, None)
                continue
        unmatched[a] = today
    for a in malformed:
        unmatched[a] = today
    keep = set(addresses)
    out = {'source': 'U.S. Census Geocoder, Public_AR_Current benchmark (https://geocoding.geo.census.gov/geocoder/)',
           'note': 'Street-address points for map pins. Listings without a point are not pinned.',
           'points': {a: points[a] for a in sorted(points) if a in keep},
           'unmatched': {a: unmatched[a] for a in sorted(unmatched) if a in keep and a not in points}}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(f'{len(out["points"])} of {len(addresses)} Ohio addresses have a street-address point; '
          f'{len(need)} looked up now; {len(out["unmatched"])} unmatched ({len(malformed)} not in "street, town, OH ZIP" form).')


if __name__ == '__main__':
    main(sys.argv[1:])
