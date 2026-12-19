"""Better points for ZIP codes whose centroid file entry is only a county-wide point.

data/public/us-zip-centroids.json (GeoNames, via Midwire) gives about 4,800 ZIP codes in big metro areas one shared,
county-wide point: every Los Angeles ZIP code sits at one spot near Torrance, every Houston ZIP code at one spot, and so
on. A search from those ZIP codes then measures miles from the wrong place. data/public/zcta-points.json (written by
scripts/import_zcta_points.py from the U.S. Census Bureau's ZCTA Gazetteer, public domain) holds the Census internal point
of each such ZIP code; fix() puts it in place of the shared point. Without that file nothing changes.
"""
import json
from collections import Counter

SHARED = 3  # a point shared by this many ZIP codes or more is a county-wide stand-in, not the ZIP code's own point


def shared(points):
    """ZIP codes whose point is shared by SHARED or more ZIP codes."""
    seen = Counter(tuple(c) for c in points.values())
    return {z for z, c in points.items() if seen[tuple(c)] >= SHARED}


def fix(points, root):
    """Replace shared points with Census ZCTA points, in place. Returns the ZIP codes changed."""
    path = root / 'data/public/zcta-points.json'
    if not path.exists():
        return set()
    census = json.loads(path.read_text())
    assert census['source_url'].startswith('https://www2.census.gov/') and census['retrieved_on'] and census['sha256']
    changed = set()
    for z in shared(points):
        c = census['points'].get(z)
        if c:
            assert 17 <= c[0] <= 72 and -180 <= c[1] <= -64, (z, c)
            points[z] = list(c)
            changed.add(z)
    return changed
