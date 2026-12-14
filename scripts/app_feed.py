#!/usr/bin/env python3
"""The app feed: app/v1/manifest.json plus one file per state, D.C. and territory, one for U.S.-wide help and one for
veterans outside the U.S.

The free Veteran Resource Guide phone app (the shared guide-app template, also used by Afromaps and Mobility Talk)
downloads these files so a state's listings work with no signal. The format is "guide-feed" version 1, the same for
every guide in the family; see app/v1/README.md.

Built from the same canonical files as the pages, never from the pages:
  - programs: prototype-data.json (Ohio and the shared federal records) and each state's programs and regional
    referrals (states/registry.json), exactly as scripts/state_registry.py assembles them
  - county veterans service offices: each state's offices file
  - VA locations: data/public/va-facilities/<st>.json
  - veteran programs, grants and events: data/opportunities/ (published listings only, as on the pages)
  - outside the U.S.: data/world/countries.json
Every field a record has is kept: the common fields the app shows, and everything else under "more". The only fields
left out are the full personal names some county lists give (representatives, regional_manager): docs/MINING.md keeps
full names out of the guide. An office's contact_first_name (first name only, owner's decision of December 14, 2026) is kept.

Points: VA locations sit at the latitude and longitude VA publishes for them ("address"). Offices, programs and grants
that serve named counties get the middle of each county (data/public/us-county-points.json, "county"), which the app
labels as approximate. Statewide and nationwide help has no point.

scripts/build_public.py writes these with everything else, so --check catches a feed that is out of date.
"""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from state_registry import BASE_URL, load_registry  # noqa: E402
from build_county_pages import label as county_label, slug  # noqa: E402
from build_opportunities import CATS as OPP_CATS, load as load_opportunities, short_id  # noqa: E402
from build_va_pages import SECTIONS as VA_SECTIONS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER = 'app/v1'
FORMAT = 'guide-feed'
VERSION = 1
PRIVATE = ('representatives', 'regional_manager')  # personal names: never published in the feed

GROUPS = [
    {'key': 'local', 'label': 'Local offices and VA locations',
     'intro': 'Your county veterans service office, VA medical centers and clinics, Vet Centers, benefits offices and cemeteries.'},
    {'key': 'help', 'label': 'Help and programs',
     'intro': 'Programs for veterans, families and caregivers: benefits help, help at home, housing, equipment, rights and care.'},
    {'key': 'grants', 'label': 'Grants, benefits and events',
     'intro': 'State and federal benefits, grants, scholarships, jobs, recreation and events open to veterans.'},
    {'key': 'world', 'label': 'Outside the U.S.',
     'intro': 'Crisis lines, veterans lines and government agencies for veterans living in other countries.'},
]
VA_KIND = {'health': 'va_health', 'vet_center': 'vet_center', 'benefits': 'va_benefits', 'cemetery': 'va_cemetery'}
# The needs a program supports. Labels follow the guide's own (templates/guide.html, const types).
NEEDS = [
    ('veteran_services', 'Veteran services'),
    ('general_navigation', 'Finding help and advocacy'),
    ('benefits_and_funding', 'Benefits and care costs'),
    ('help_at_home', 'Help at home'),
    ('housing', 'Housing help'),
    ('equipment_home_accessibility', 'Equipment and home accessibility'),
    ('caregiver_support', 'Caregiver support'),
    ('caregiver_respite', 'Caregiver respite'),
    ('care_facilities', 'Care facilities'),
    ('resident_rights', 'Rights in care and complaints'),
    ('dd_intake_service_coordination', 'Developmental disability support'),
    ('child_development_autism', 'Child development and autism'),
    ('employment_transition', 'Employment and transition'),
    ('education_special_education', 'Special education'),
]
WORLD_KIND = [('crisis_line', 'Crisis lines'), ('veterans_line', 'Veterans support lines'), ('agency', 'Government agencies'),
              ('emergency', 'Emergency numbers')]
CATEGORIES = (
    [{'key': 'county_office', 'label': 'County veterans service offices', 'group': 'local'}]
    + [{'key': VA_KIND[k], 'label': h, 'group': 'local'} for k, h, _ in VA_SECTIONS]
    + [{'key': k, 'label': v, 'group': 'help'} for k, v in NEEDS]
    + [{'key': 'grant_' + k, 'label': h, 'group': 'grants'} for k, h, _, _ in OPP_CATS]
    + [{'key': 'world_' + k, 'label': v, 'group': 'world'} for k, v in WORLD_KIND]
)
STATUS = {'official_source_reviewed': 'Checked against the official source.',
          'official_search_extract_only': 'Only a search excerpt of the official page was read; confirm the details.',
          'needs_recheck': 'Needs confirmation; details may have changed.',
          'imported_unverified': 'Not re-reviewed yet; confirm the details.'}
EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$', re.I)
STREET = re.compile(r'\d+[A-Za-z]?\s+\S')


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n'


def _rest(record, used):
    return {k: v for k, v in record.items() if k not in used and k not in PRIVATE}


def _join(items):
    items = list(items)
    return ', '.join(items[:-1]) + ' and ' + items[-1] if len(items) > 1 else ''.join(items)


def _email(value):
    value = (value or '').strip()
    return value if EMAIL.match(value) else ''


def _points(names, county_points, place_kind='county'):
    out = []
    for name in names:
        p = county_points.get(name)
        if p:
            out.append({'lat': p[0], 'lon': p[1], 'precision': place_kind, 'label': f'{name} County' if place_kind == 'county' and not re.search(r'(County|Parish|Borough|Area|City|Municipality)$', name) else name})
    return out


def _place(names, state_name):
    if not names:
        return f'Anywhere in {state_name}' if state_name else 'Across the U.S.'
    if len(names) > 4:
        return f'{len(names)} counties in {state_name}'
    return f'{_join(names)} {"counties" if len(names) > 1 else "County"}, {state_name}'


def program(r, region, state, page, county_points):
    counties = [a for a in r.get('service_area', []) if a in county_points]
    needs = [n for n in r.get('needs_supported', []) if n in dict(NEEDS)] or ['general_navigation']
    contact = r.get('public_contact') or {}
    evidence = r.get('source_evidence') or []
    checked = (r.get('verification') or {}).get('last_reviewed_on') or max((e.get('reviewed_on') or '' for e in evidence), default='')
    notes = list(r.get('constraints') or [])
    if contact.get('phone_label'):
        notes.append(f'Phone: {contact["phone_label"]}.')
    status = STATUS.get((r.get('verification') or {}).get('record_status'))
    if status:
        notes.append(status)
    q = '?q=' + quote(r['name']) + ('&county=' + quote(counties[0]) if len(counties) == 1 else '')
    return {
        'id': r['program_id'],
        'name': r['name'],
        'category': needs[0],
        'categories': needs,
        'group': 'help',
        'region': region,
        'place': _place(counties, state['name'] if state else ''),
        'summary': r.get('description', ''),
        'who': '',
        'how_to_start': r.get('next_step', ''),
        'notes': notes,
        'phone': contact.get('phone') or '',
        'email': _email(contact.get('email')),
        'web': r.get('official_url') or '',
        'address': None,
        'points': _points(counties, county_points),
        'source': {'url': (evidence[0].get('url') if evidence else '') or r.get('official_url', ''), 'checked': checked},
        'page': page + q,
        'more': _rest(r, ('program_id', 'name', 'description', 'next_step')),
    }


def office(r, region, state, county_points):
    name = county_label(r)
    statewide = r.get('county_type') == 'statewide'
    line = (r.get('address') or '').strip()
    notes = []
    if r.get('hours'):
        notes.append(f'Hours: {r["hours"]}')
    if r.get('note'):
        notes.append(r['note'])
    return {
        'id': 'office-' + slug(name),
        'name': f'{name} veterans service office' if not statewide else (r.get('organization') or f'{state["name"]} veterans service office'),
        'category': 'county_office',
        'categories': ['county_office'],
        'group': 'local',
        'region': region,
        'place': name if statewide else f'{name}, {state["name"]}',
        'summary': ('Free help for veterans, survivors and families applying for VA and state benefits: disability '
                    'compensation, pension, survivor benefits, health care enrollment and records.'),
        'who': f'Veterans, survivors and families in {name}.',
        'how_to_start': 'Call for hours and an appointment. Bring your DD214 if you have it.',
        'notes': notes,
        'phone': r.get('phone') or '',
        'email': _email(r.get('email')),
        'web': r.get('website') or '',
        'address': {'line': line} if STREET.search(line) else None,
        'points': [] if statewide else _points([r['county']], county_points),
        'source': {'url': r.get('source_url', ''), 'checked': r.get('reviewed_on', '')},
        'page': f'{BASE_URL}counties/{state["code"].lower()}/{slug(name)}.html',
        'more': _rest(r, ('phone', 'website', 'source_url', 'reviewed_on', 'hours')),
    }


def va_location(r, region, state, dataset):
    blurb = {k: b for k, _, b in VA_SECTIONS}.get(r['kind'], '')
    line = ', '.join(x for x in (r.get('address'), r.get('city'), f'{r.get("state", "")} {r.get("zip", "")}'.strip()) if x)
    notes = [x for x in (f'Hours: {r["hours"]}' if r.get('hours') else '',
                         f'Mental health clinic: {r["mental_health_phone"]}' if r.get('mental_health_phone') else '',
                         r.get('notice') or '') if x]
    has_point = isinstance(r.get('lat'), (int, float)) and isinstance(r.get('long'), (int, float))
    return {
        'id': 'va-location-' + r['id'].lower(),
        'name': r['name'],
        'category': VA_KIND.get(r['kind'], 'va_health'),
        'categories': [VA_KIND.get(r['kind'], 'va_health')],
        'group': 'local',
        'region': region,
        'place': f'{r.get("city", "")}, {state["name"]}'.strip(', '),
        'summary': (r['classification'] + '. ' if r.get('classification') else '') + blurb,
        'who': '',
        'how_to_start': '',
        'notes': notes,
        'phone': r.get('phone') or '',
        'email': '',
        'web': r.get('website') or '',
        'address': {'line': line, 'street': r.get('address', ''), 'city': r.get('city', ''), 'state': r.get('state', ''), 'zip': r.get('zip', '')},
        'points': [{'lat': r['lat'], 'lon': r['long'], 'precision': 'address', 'label': line}] if has_point else [],
        'source': {'url': r.get('source_url', ''), 'checked': r.get('retrieved_on', '')},
        'page': f'{BASE_URL}va-locations/{state["code"].lower()}/#{r["id"]}',
        'more': dict(_rest(r, ('id', 'name', 'phone', 'website', 'source_url', 'retrieved_on')), dataset=dataset),
    }


def grant(r, region, state, county_points):
    counties = [c for c in r.get('counties') or [] if c in county_points]
    folder = state['code'].lower() if state else 'us'
    notes = [x for x in (f'Deadline: {r["deadline"]}' if r.get('deadline') else '',
                         f'Cost: {r["cost"]}' if r.get('cost') else '',
                         f'Where: {r["location"]}' if r.get('location') else '') if x]
    if r.get('status') == 'paused':
        notes.insert(0, 'Paused right now; check the source for when it reopens.')
    if state and r.get('scope') in ('county', 'region') and r.get('counties'):
        place = _place(r['counties'], state['name'])
    else:
        place = f'Anywhere in {state["name"]}' if state else (r.get('location') or 'Across the U.S.')
    return {
        'id': 'grant-' + short_id(r),
        'name': r['name'],
        'category': 'grant_' + r['category'],
        'categories': ['grant_' + r['category']],
        'group': 'grants',
        'region': region,
        'place': place,
        'summary': r.get('summary', ''),
        'who': r.get('eligibility') or '',
        'how_to_start': r.get('how_to_apply') or '',
        'notes': notes,
        'phone': r.get('phone') or '',
        'email': '',
        'web': r.get('apply_url') or '',
        'address': None,
        'points': _points(counties, county_points),
        'source': {'url': r.get('source_url', ''), 'checked': r.get('checked_on', '')},
        'page': f'{BASE_URL}opportunities/{folder}/{short_id(r)}.html',
        'more': _rest(r, ('id', 'name', 'summary', 'eligibility', 'how_to_apply', 'apply_url', 'phone', 'source_url', 'checked_on')),
    }


def world_lines(c):
    page = f'{BASE_URL}world/{c["slug"]}.html'
    out = []
    em = c.get('emergency') or {}
    if em.get('numbers'):
        nums = em['numbers']
        out.append({
            'id': f'world-{c["slug"]}-emergency', 'name': f'Emergency numbers in {c["name"]}',
            'category': 'world_emergency', 'categories': ['world_emergency'], 'group': 'world', 'region': 'WORLD',
            'place': c['name'], 'summary': '; '.join(f'{n["label"]}: {n["display"]}' for n in nums),
            'who': '', 'how_to_start': '', 'notes': [], 'phone': nums[0]['display'], 'email': '', 'web': '',
            'address': None, 'points': [], 'source': {'url': em.get('source_url', ''), 'checked': em.get('checked_on', '')},
            'page': page, 'more': {'country': c['name'], 'emergency': em},
        })
    for i, line in enumerate(c.get('lines') or [], 1):
        nums = line.get('numbers') or []
        notes = [f'{n["label"]}: {n["display"]}' for n in nums[1:]]
        notes += [x for x in (f'Hours: {line["hours"]}' if line.get('hours') else '', line.get('partial') or '') if x]
        out.append({
            'id': f'world-{c["slug"]}-{i}', 'name': line['name'],
            'category': 'world_' + line['kind'], 'categories': ['world_' + line['kind']], 'group': 'world', 'region': 'WORLD',
            'place': c['name'], 'summary': line.get('about', ''), 'who': '', 'how_to_start': '', 'notes': notes,
            'phone': nums[0]['display'] if nums else '', 'email': '', 'web': line.get('website') or '',
            'address': None, 'points': [], 'source': {'url': line.get('source_url', ''), 'checked': line.get('checked_on', '')},
            'page': page,
            'more': dict({k: v for k, v in line.items() if k not in ('name', 'about', 'website', 'source_url', 'checked_on')},
                         country=c['name'], vcl_note=c.get('vcl_note'), fmp_note=c.get('fmp_note')),
        })
    return out


def regions(root=ROOT):
    """(code, name, kind, page, listings) for every region: the states and territories in menu order, then U.S.-wide,
    then outside the U.S."""
    states = load_registry(root)
    base = json.loads((root / 'prototype-data.json').read_text())
    federal = json.loads((root / 'data/public/federal-resource-ids.json').read_text())
    points = json.loads((root / 'data/public/us-county-points.json').read_text())['points']
    grants = load_opportunities()
    va_dir = root / 'data/public/va-facilities'
    out = []
    for s in states:
        code = s['code']
        page = BASE_URL + ('' if s.get('base') else s['page'])
        cp = points.get(code, {})
        if s.get('base'):
            progs = [r for r in base if r['program_id'] not in federal]
        else:
            progs = (json.loads((root / s['programs']).read_text()) + json.loads((root / s['referrals']).read_text()))
        rows = [program(r, code, s, page, cp) for r in progs]
        rows += [office(r, code, s, cp) for r in json.loads((root / s['offices']).read_text())]
        va = va_dir / f'{code.lower()}.json'
        if va.exists():
            data = json.loads(va.read_text())
            dataset = {k: data[k] for k in ('source', 'evidence_level', 'review_method') if k in data}
            rows += [va_location(r, code, s, dataset) for r in data['rows']]
        rows += [grant(r, code, s, cp) for r in grants.get(code, [])]
        kind = 'territory' if s.get('territory') else 'state'
        out.append((code, s['name'], kind, page, rows, cp))
    by_id = {r['program_id']: r for r in base}
    us = [program(dict(by_id[i], service_area=['National']), 'US', None, BASE_URL, {}) for i in federal]
    for row in us:
        row['place'] = 'Across the U.S.'
    us += [grant(r, 'US', None, {}) for r in grants.get('national', [])]
    out.append(('US', 'Across the U.S.', 'national', BASE_URL, us, {}))
    world = json.loads((root / 'data/world/countries.json').read_text(encoding='utf-8'))
    rows = [x for c in world['countries'] for x in world_lines(c)]
    out.append(('WORLD', 'Outside the U.S.', 'world', BASE_URL + 'world/', rows, {}))
    return out


README = """# Veteran Resource Guide app feed (guide-feed, version 1)

Built by `scripts/app_feed.py` on every `python3 scripts/build_public.py` run. Do not edit these files by hand.

The free Veteran Resource Guide phone app (the shared guide-app template) downloads them so a state's listings work
without a signal. Every guide in the family publishes the same format at its own `/app/v1/`.

- `manifest.json`: the guide, its groups and categories, and one entry per region with its file, listing count, size,
  SHA-1, a box around its points and the newest check date. `edition` changes whenever any region file changes.
- `regions/<code>.json`: every listing in one region (`oh`, the other states, D.C. and the territories, `us` for help
  open in every state, `world` for veterans outside the U.S.).

Each listing has `id`, `name`, `category`, `categories`, `group`, `region`, `place`, `summary`, `who`, `how_to_start`,
`notes` (short things to know: hours, limits, source status), `phone`, `email`, `web`, `address` (street address or
null), `points`, `source` (`url` and `checked` date), `page` (the listing on guide.vethomeguard.org) and `more` (every
other field the canonical record has). VA locations sit at VA's published latitude and longitude (`precision:
"address"`); offices, programs and grants for named counties sit at the middle of each county (`precision: "county"`),
which the app labels as approximate.
"""


def outputs(root=ROOT):
    """{path: text} for app/v1/."""
    result = {f'{FOLDER}/README.md': README}
    listed = []
    for code, name, kind, page, rows, cp in regions(root):
        seen = set()
        for row in rows:
            if row['id'] in seen:
                raise ValueError(f'app feed {code}: two listings share the id {row["id"]}')
            seen.add(row['id'])
        rows.sort(key=lambda x: (x['name'].lower(), x['id']))
        body = _dump({'format': FORMAT, 'version': VERSION, 'region': code, 'listings': rows})
        fname = f'regions/{code.lower()}.json'
        result[f'{FOLDER}/{fname}'] = body
        dates = [x['source']['checked'] for x in rows if x['source']['checked']]
        # A box around the region's counties and points lets the app pick the region a phone is in, offline.
        lats = [p['lat'] for x in rows for p in x['points']] + [p[0] for p in cp.values()]
        lons = [p['lon'] for x in rows for p in x['points']] + [p[1] for p in cp.values()]
        listed.append({
            'code': code, 'name': name, 'kind': kind, 'page': page, 'file': fname,
            'count': len(rows), 'with_points': sum(1 for x in rows if x['points']),
            'at_street_address': sum(1 for x in rows if any(p['precision'] == 'address' for p in x['points'])),
            'bytes': len(body.encode('utf-8')), 'sha1': hashlib.sha1(body.encode('utf-8')).hexdigest(),
            'box': [round(min(lats), 4), round(min(lons), 4), round(max(lats), 4), round(max(lons), 4)] if lats else None,
            'updated': max(dates) if dates else '',
        })
    manifest = {
        'format': FORMAT, 'version': VERSION,
        # Changes whenever any region file changes; no clock time, so a build with nothing new writes the same files.
        'edition': hashlib.sha1(''.join(x['sha1'] for x in listed).encode()).hexdigest()[:12],
        'updated': max(x['updated'] for x in listed),
        'guide': {
            'id': 'veterans', 'name': 'Veteran Resource Guide', 'tagline': 'Help for veterans, close to home.',
            'description': ('A free guide for veterans, families and caregivers: county veterans service offices, VA '
                            'locations, programs, grants and benefits in every state, D.C. and the territories, plus help '
                            'for veterans living outside the U.S. Created and maintained by Travis Vought and shared by '
                            'Veteran Home Guardians.'),
            'site': BASE_URL, 'corrections': 'travis@vethomeguard.org',
        },
        'groups': GROUPS,
        'categories': CATEGORIES,
        'regions': listed,
        'points_note': ('VA locations sit at the address VA publishes. County offices and programs for named counties are '
                        'placed at the middle of the county, so their distance is approximate. Statewide and nationwide '
                        'help has no point; search for it instead.'),
        'credits': [
            {'name': 'VA Facilities API', 'url': 'https://developer.va.gov/explore/facilities', 'for': 'VA locations'},
            {'name': 'GeoNames ZIP code centers (CC BY 3.0), averaged by county', 'url': 'https://www.geonames.org/', 'for': 'county middle points'},
        ],
    }
    result[f'{FOLDER}/manifest.json'] = _dump(manifest)
    return result


if __name__ == '__main__':
    for name, text in outputs().items():
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    print('Wrote', FOLDER)
