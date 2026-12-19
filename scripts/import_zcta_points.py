"""Census ZCTA points for the ZIP codes our centroid file gives only a shared, county-wide point (see zip_points.py).

    python3 scripts/import_zcta_points.py

Downloads the U.S. Census Bureau's ZCTA Gazetteer file (newest year that answers), keeps the internal point
(INTPTLAT, INTPTLONG) of each ZIP code that data/public/us-zip-centroids.json gives a shared point, and writes
data/public/zcta-points.json with the file's address, its SHA-256 and the date read. Census data is public domain.
Runs in GitHub Actions (.github/workflows/geocode-findbingo.yml), because census.gov is not reachable from every machine.
"""
import csv, hashlib, io, json, subprocess, sys, zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from zip_points import shared  # noqa: E402

OUT = ROOT / 'data/public/zcta-points.json'
URL = 'https://www2.census.gov/geo/docs/maps-data/data/gazetteer/{y}_Gazetteer/{y}_Gaz_zcta_national.zip'


def download():
    for year in range(date.today().year, 2019, -1):
        url = URL.format(y=year)
        got = subprocess.run(['curl', '-sS', '-f', '-L', '-m', '300', url], capture_output=True)
        if got.returncode == 0 and got.stdout[:2] == b'PK':
            return url, got.stdout
    raise SystemExit('No ZCTA Gazetteer file answered; nothing was written.')


def main():
    url, blob = download()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = next(n for n in z.namelist() if n.endswith('.txt'))
        text = z.read(name).decode('utf-8-sig')
    first = text.split('\n', 1)[0]
    delim = max('\t|,', key=first.count)  # tab in older years; newer files may use another separator
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    head = [h.strip().upper() for h in rows[0]]
    col = lambda *names: next((i for i, h in enumerate(head) for n in names if h == n or h.startswith(n)), None)
    gi, la, lo = col('GEOID'), col('INTPTLAT'), col('INTPTLONG', 'INTPTLON')
    if None in (gi, la, lo):
        raise SystemExit(f'Unexpected columns in {url} ({name}): {head[:12]}; nothing was written.')
    census = {r[gi].strip()[-5:]: [round(float(r[la]), 5), round(float(r[lo]), 5)] for r in rows[1:] if len(r) > max(gi, la, lo) and r[la].strip()}
    centroids = json.loads((ROOT / 'data/public/us-zip-centroids.json').read_text())
    want = shared(centroids)
    points = {z: census[z] for z in sorted(want) if z in census}
    out = {'source_url': url, 'source_file': name, 'sha256': hashlib.sha256(blob).hexdigest(), 'retrieved_on': date.today().isoformat(),
           'provider': 'U.S. Census Bureau, Gazetteer Files (ZIP Code Tabulation Areas), public domain',
           'note': 'Internal points (INTPTLAT, INTPTLONG) only for ZIP codes that us-zip-centroids.json gives a point shared by '
                   'three or more ZIP codes. zip_points.fix() uses them in place of the shared point.',
           'points': points}
    OUT.write_text(json.dumps(out, separators=(',', ':')) + '\n')
    print(f'{len(points)} of {len(want)} shared-point ZIP codes have a Census ZCTA point ({url}).')


if __name__ == '__main__':
    main()
