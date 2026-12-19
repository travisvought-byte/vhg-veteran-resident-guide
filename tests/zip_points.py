"""Metro ZIP codes with a shared, county-wide centroid get the Census ZCTA point (scripts/zip_points.py)."""
import json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import zip_points

pts = {'90001': [33.9, -118.2], '90210': [33.78659, -118.29866], '90401': [33.78659, -118.29866], '91733': [33.78659, -118.29866],
       '10001': [40.75, -73.99], '10002': [40.75, -73.99]}
assert zip_points.shared(pts) == {'90210', '90401', '91733'}, 'three or more ZIP codes on one point; two may be a town and its PO boxes'
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / 'data/public').mkdir(parents=True)
    assert zip_points.fix(dict(pts), root) == set(), 'no Census file, no change'
    (root / 'data/public/zcta-points.json').write_text(json.dumps({'source_url': 'https://www2.census.gov/x.zip', 'retrieved_on': '2026-12-19', 'sha256': 'ab',
                                                                    'points': {'90210': [34.1, -118.41], '91733': [34.04, -118.05]}}))
    fixed = dict(pts)
    assert zip_points.fix(fixed, root) == {'90210', '91733'}
    assert fixed['90210'] == [34.1, -118.41] and fixed['90401'] == pts['90401'] and fixed['10001'] == pts['10001'], 'only shared points with a Census point change'
real = ROOT / 'data/public/zcta-points.json'
if real.exists():
    census = json.loads(real.read_text())
    centroids = json.loads((ROOT / 'data/public/us-zip-centroids.json').read_text())
    assert set(census['points']) <= zip_points.shared(centroids), 'the file holds only ZIP codes with a shared point'
    assert census['source_url'].startswith('https://www2.census.gov/') and len(census['sha256']) == 64
geo = ROOT / 'data/public/findbingo-geocodes.json'
if geo.exists():
    g = json.loads(geo.read_text())
    data = json.loads((ROOT / 'findbingo-site/data.json').read_text())
    for r in data['venues'] + data['licensed']:
        p = g['points'].get(r['address'])
        assert (r.get('point') == [p['lat'], p['lon']]) if p and r['state'] != 'OH' else 'point' not in r, r['id']
print('PASS: metro ZIP points from the Census ZCTA file only replace shared county-wide points; street-address points reach data.json.')
