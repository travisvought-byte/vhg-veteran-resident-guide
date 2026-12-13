#!/usr/bin/env python3
"""Street-address map points for the state veterans homes finder, from the U.S. Census Geocoder.

    python3 scripts/geocode_state_homes.py

Writes data/public/state-veterans-homes-geocodes.json: {"matches": {query: {lat, lon, match, matched_address,
geocoded_on}}, "unmatched": {query: date}}. Only the geocoder's own matches in the home's own state are kept, so a pin
always sits on the street address the listing gives; an address it cannot match gets no pin and stays in the list.
scripts/build_state_homes.py reads the file. The geocoder is not reachable from every machine; run this where it is
(for example a GitHub Actions runner), then run scripts/build_public.py.
"""
import csv, io, json, subprocess, sys, tempfile, time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_state_homes import GEOCODES, records, query  # noqa: E402

BATCH = 'https://geocoding.geo.census.gov/geocoder/locations/addressbatch'


def lookup(rows):
    """rows: [(query, street, city, state, zip)] -> {query: census result row}."""
    with tempfile.NamedTemporaryFile('w', suffix='.csv', newline='') as f:
        csv.writer(f).writerows([i, street, city, st, z] for i, (_, street, city, st, z) in enumerate(rows))
        f.flush()
        for attempt in range(4):
            try:
                text = subprocess.run(['curl', '-sS', '-m', '300', '-A', 'guide.vethomeguard.org data pipeline (+https://guide.vethomeguard.org/privacy.html)',
                                       '-F', f'addressFile=@{f.name}', '-F', 'benchmark=Public_AR_Current', BATCH],
                                      capture_output=True, text=True, check=True).stdout
                result = list(csv.reader(io.StringIO(text)))
                if result and len(result[0]) >= 3:
                    break
            except subprocess.CalledProcessError:
                pass
            time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit('The Census geocoder did not answer; nothing was written.')
    return {rows[int(r[0])][0]: r for r in result if r and r[0].isdigit()}


def main():
    today = date.today().isoformat()
    homes, _ = records()
    need = sorted({(query(r), r['street'], r['city'], r['state'], r.get('zip') or '') for r in homes if query(r)})
    found = lookup(need)
    matches, unmatched = {}, {}
    for q, _, _, st, _ in need:
        r = found.get(q)
        # Result row: id, input, Match/No_Match/Tie, Exact/Non_Exact, matched address, "lon,lat", tiger id, side
        if r and len(r) > 5 and r[2] == 'Match' and r[5] and f', {st}, ' in r[4]:
            lon, lat = (float(x) for x in r[5].split(','))
            matches[q] = {'lat': round(lat, 6), 'lon': round(lon, 6), 'match': r[3], 'matched_address': r[4], 'geocoded_on': today}
        else:
            unmatched[q] = today
    GEOCODES.write_text(json.dumps({
        'source': 'U.S. Census Geocoder, Public_AR_Current benchmark (https://geocoding.geo.census.gov/geocoder/)',
        'note': 'Street-address points for the state veterans homes map. A home without a match is listed but not pinned.',
        'matches': dict(sorted(matches.items())), 'unmatched': dict(sorted(unmatched.items()))}, indent=1, ensure_ascii=False) + '\n')
    print(f'{len(matches)} of {len(need)} street addresses matched; {len(unmatched)} unmatched.')


if __name__ == '__main__':
    main()
