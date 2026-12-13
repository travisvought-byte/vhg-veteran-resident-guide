#!/usr/bin/env python3
"""State veterans homes in every state (December 13, 2026).

People search "[state] veterans home" and "state veterans nursing home near me" when a veteran can no longer live
alone. The guide already held each state's homes as program listings (data/opportunities/<st>.json), read from the
state veterans agency's own pages, but they sat among grants and scholarships. This gathers them into one finder:

  state-veterans-homes/index.html        every state, how many homes and where
  state-veterans-homes/<st>/index.html   each home in one state: address, phone, care offered, who can apply, cost,
                                         beds and waiting list where the state publishes them, how to apply, source
  data/public/state-veterans-homes.json  the same records, every field of each listing kept

It also adds the state's homes, nearest first, to every county veterans office page in that state, and a link from
each state guide. Which listings are homes is decided by hand in data/state-veterans-homes.json; nothing here is new
research, so a correction to a listing changes the finder on the next build.

Map pins sit only on street addresses the U.S. Census Geocoder matched (data/public/state-veterans-homes-geocodes.json,
when present); a home without a match stays in the list with no pin. Distances on county pages are straight-line miles
from the county's approximate middle (data/public/us-county-points.json) to the home's matched street address, or,
without a match, to the middle of its ZIP code (data/public/us-zip-centroids.json), and each page says so.
Run by scripts/build_public.py.
"""
import json
import re
from html import escape
from pathlib import Path

import place_map
from build_county_pages import (BASE_URL, STYLE, e, label, load_points, miles, page as county_page, slug, tel, when)
from build_opportunities import FOLDER as OPP, short_id
from visuals import icon

ROOT = Path(__file__).resolve().parents[1]
FOLDER = 'state-veterans-homes'
SELECTION = ROOT / 'data/state-veterans-homes.json'
PUBLIC = 'data/public/state-veterans-homes.json'
GEOCODES = ROOT / 'data/public/state-veterans-homes-geocodes.json'
CMS_URL = 'https://data.cms.gov/provider-data/dataset/4pq5-n9py'
CMS_TITLE = 'CMS Nursing Home Provider Information (Medicare and Medicaid certified nursing homes)'
MOBILITY_STATES = 'https://mobilitytalk.org/states/'

ADDRESS = re.compile(r'^(?P<head>.+),\s*(?P<city>[^,]+),\s*(?P<st>[A-Z]{2})(?:\s+(?P<zip>\d{5})(?:-\d{4})?)?'
                     r'\s*(?:\((?P<county>[^)]*?)(?: County)?\))?\s*$')

# What each kind of care is called in a listing's own name and summary. Shown as words, never color alone.
CARE = [('Skilled nursing', r'skilled|nursing home|nursing care|nursing facility|long-term care|long term care|healthcare center'),
        ('Memory care', r'memory|dementia|alzheimer'),
        ('Assisted living or domiciliary', r'domicil|assisted living|residential home|independent living|personal care'),
        ('Short-term rehab', r'rehab')]

EXTRA = ('.home{border-top:4px solid var(--gold)}.home h3{font:700 21px/1.3 Georgia,serif;color:var(--navy);margin:0 0 4px}'
         '.chips{list-style:none;padding:0;margin:6px 0;display:flex;flex-wrap:wrap;gap:6px}'
         '.chips li{border:1px solid var(--line);border-radius:14px;padding:2px 10px;font-size:15px;background:#f3f6f4}'
         'dl.facts{display:grid;grid-template-columns:minmax(8em,max-content) 1fr;gap:6px 14px;margin:10px 0}'
         'dl.facts dt{font-weight:650}dl.facts dd{margin:0}'
         '.box{background:#fff;border:1px solid var(--line);border-left:5px solid var(--green);border-radius:6px;padding:14px 18px;margin:14px 0}'
         'table{width:100%;border-collapse:collapse;background:#fff;font-size:16px}th,td{border:1px solid var(--line);padding:8px 10px;'
         'text-align:left;vertical-align:top}th{background:#edf2ef}'
         '@media (max-width:560px){dl.facts{grid-template-columns:1fr}dl.facts dd{margin-bottom:6px}}')


def states():
    return [s for s in json.loads((ROOT / 'states/registry.json').read_text()) if not s.get('territory')]


def listings():
    found = {}
    for path in sorted((ROOT / 'data/opportunities').glob('*.json')):
        for r in json.loads(path.read_text())['listings']:
            found[r['id']] = r
    return found


def geocodes():
    return json.loads(GEOCODES.read_text()).get('matches', {}) if GEOCODES.is_file() else {}


def zip_points():
    return json.loads((ROOT / 'data/public/us-zip-centroids.json').read_text())


def parse(address):
    """Street, city, ZIP and county from 'street, City, ST 12345 (X County)'; None when the listing gives no street."""
    m = ADDRESS.match((address or '').strip())
    # A description of the site rather than an address ("33 acres about 5 miles north of ...") is not a street.
    if not m or not re.search(r'\d|^One ', m['head']) or re.search(r'\bacres\b|future address|\boff\b', m['head']):
        return None
    # Keep the part of the head that is the street: drop an agency name before it and a PO box after it.
    parts = [p.strip() for p in m['head'].split(',')]
    while len(parts) > 1 and not re.match(r'^[#\dA-Z]?\d', parts[0]) and re.search(r'\d', ', '.join(parts[1:])):
        parts.pop(0)
    parts = [p for p in parts if not re.match(r'(?i)p\.?\s*o\.?\s*box', p)]
    return {'street': ', '.join(parts), 'city': m['city'].strip(), 'zip': m['zip'] or '', 'county': (m['county'] or '').strip()}


def care(text):
    return [name for name, pattern in CARE if re.search(pattern, text, re.I)]


def query(r):
    return f'{r["street"]}, {r["city"]}, {r["state"]} {r["zip"]}' if r.get('street') else ''


def records(root=ROOT):
    """Every home and statewide home system, in state order, with every field of its listing kept."""
    picked = json.loads(SELECTION.read_text())
    found = listings()
    ohio = {f['id']: f for f in json.loads((root / 'data/public/ohio-facilities.json').read_text())}
    geo, zips = geocodes(), zip_points()
    out, notes = [], {}
    for code, spec in sorted(picked['states'].items()):
        if spec.get('note'):
            notes[code] = spec['note']
        for lid in spec['listings']:
            r = found[lid]
            if r['state'] != code:
                raise ValueError(f'{lid}: listed under {code} but the listing says {r["state"]}')
            text = f'{r["name"]} {r["summary"]}'
            sites = [s.strip() for s in (r.get('location') or '').split(';')]
            labelled = len(sites) > 1 and all(re.match(r'^[A-Z][\w .\'-]+:\s', s) or ',' in s for s in sites)
            if labelled:
                # One listing naming several homes, each "Town: street, Town, ST ZIP" (Arizona).
                for s in sites:
                    town, _, where = s.partition(': ') if ': ' in s else (s.split(',')[0], '', s)
                    rec = dict(r, record_id=f'{lid}-{slug(town)}', listing_id=lid, kind='home',
                               name=f'{r["name"]}: {town.strip()}', address=where.strip(), care=care(text))
                    rec.update(parse(where) or {'street': '', 'city': town.strip(), 'zip': '', 'county': ''})
                    out.append(rec)
                continue
            where = parse(r.get('location'))
            # One listing for a state's several homes with no single street address (California, Maine, Ohio, Texas).
            system = not where and bool(re.search(r'Homes\b', r['name']))
            rec = dict(r, record_id=lid, listing_id=lid, kind='system' if system else 'home', address=r.get('location') or '',
                       care=care(text))
            rec.update(where or {'street': '', 'city': '' if system else spec.get('towns', {}).get(lid) or
                                 re.split(r',', r.get('location') or '')[0].strip(), 'zip': '', 'county': ''})
            out.append(rec)
        for fid in spec.get('cms_facilities', []):
            f = ohio[fid]
            where = parse(f['address'])
            out.append({'record_id': fid, 'listing_id': None, 'kind': 'home', 'state': code, 'name': f['name'],
                        'organization': 'Ohio Department of Veterans Services', 'address': f['address'], 'phone': f['phone'],
                        'ccn': f['ccn'], 'beds': f['beds'], 'ownership': f['ownership'], 'county_from_source': f['county'],
                        'summary': f'A CMS-certified nursing home with {f["beds"]} certified beds, run by the state of Ohio for veterans.',
                        'care': ['Skilled nursing'], 'source_url': CMS_URL, 'source_title': CMS_TITLE,
                        'checked_on': f['reviewed_on'], **(where or {})})
    for r in out:
        q = query(r)
        g = geo.get(q) if q else None
        if g:
            r['lat'], r['lon'], r['point'] = g['lat'], g['lon'], 'street'
            r['geocode_match'] = g.get('matched_address', '')
        elif r.get('zip') and r['zip'] in zips:
            r['lat'], r['lon'], r['point'] = zips[r['zip']][0], zips[r['zip']][1], 'zip'
        else:
            r['point'] = None
    return out, notes


def public_json(rows, notes):
    keep = [{k: v for k, v in r.items()} for r in rows]
    return json.dumps({
        'about': ('State veterans homes by state, built by scripts/build_state_homes.py from the listings named in '
                  'data/state-veterans-homes.json (each read from the state veterans agency or the home\'s own page; '
                  'source_url and checked_on on every record) and, for Ohio, CMS nursing home data. Every field of each listing '
                  'is kept. kind "system" is one listing for several homes with no single street address. point: "street" '
                  'when the Census Geocoder matched the street address, "zip" when only the ZIP code\'s middle is known (used for '
                  'distances, never for a map pin). Do not edit by hand.'),
        'homes': keep, 'no_home_on_file': notes}, indent=2, ensure_ascii=False) + '\n'


# ---------------------------------------------------------------- pages
def page_path(code):
    return f'{FOLDER}/{code.lower()}/index.html'


def maps_link(r):
    q = r.get('address') if r.get('street') else ''
    if not q:
        return ''
    from urllib.parse import quote
    q = quote(re.sub(r'\s*\(.*?\)\s*$', '', q))
    return f'<a href="https://www.openstreetmap.org/search?query={q}" rel="noopener">Find it on a map</a>'


def capacity_lines(r):
    cap = r.get('capacity') or {}
    out = []
    for key, words in [('slots', 'Beds or units'), ('served', 'Residents'), ('waitlist', 'Waiting list'), ('applicants', 'Applicants')]:
        if cap.get(key):
            out.append((words, cap[key]))
    if out and cap.get('figure_date'):
        out.append(('Figures from', cap['figure_date']))
    return out


def card(r, up):
    pin = (f' data-pm-lat="{r["lat"]:.6f}" data-pm-lon="{r["lon"]:.6f}" data-pm-kind="'
           f'{"assisted" if r["care"] == ["Assisted living or domiciliary"] else "facility"}" data-pm-sub="{e(r.get("city") or "")}"'
           if r.get('point') == 'street' else '')
    parts = [f'<article class="home" id="{e(r["record_id"])}"{pin}><h3>{e(r["name"])}</h3>']
    if r.get('organization'):
        parts.append(f'<p class="meta" style="margin:0">Run by {e(r["organization"])}</p>')
    if r.get('phone'):
        parts.append(f'<p class="phone">{icon("phone", up)}{tel(r["phone"])}</p>')
    if r.get('address'):
        parts.append(f'<p>{icon("pin", up)}{e(r["address"])}' + (f' · {maps_link(r)}' if maps_link(r) else '') + '</p>')
    if r.get('care'):
        parts.append('<ul class="chips" aria-label="Care offered">' + ''.join(f'<li>{e(c)}</li>' for c in r['care']) + '</ul>')
    parts.append(f'<p>{e(r.get("summary"))}</p>')
    facts = []
    for key, words in [('eligibility', 'Who can apply'), ('how_to_apply', 'How to apply'), ('cost', 'Cost'), ('deadline', 'When to apply')]:
        if r.get(key):
            facts.append((words, e(r[key])))
    facts += [(w, e(v)) for w, v in capacity_lines(r)]
    if r.get('beds'):
        facts.append(('Certified beds', e(r['beds'])))
    if facts:
        parts.append('<dl class="facts">' + ''.join(f'<dt>{w}</dt><dd>{v}</dd>' for w, v in facts) + '</dl>')
    links = []
    if r.get('apply_url'):
        links.append(f'<a href="{e(r["apply_url"])}" rel="noopener">Application or how to apply (official)</a>')
    if r.get('listing_id'):
        links.append(f'<a href="{up}{OPP}/{r["state"].lower()}/{e(short_id({"id": r["listing_id"]}))}.html">Full listing in the guide</a>')
    if links:
        parts.append('<p>' + ' · '.join(links) + '</p>')
    if r.get('notes'):
        parts.append(f'<p class="small"><strong>Notes:</strong> {e(r["notes"])}</p>')
    parts.append(f'<p class="meta">Source: <a href="{e(r["source_url"])}" rel="noopener">{e(r["source_title"])}</a>. '
                 f'Checked {when(r.get("checked_on"))}. Call the home to confirm beds, rates and admissions.</p></article>')
    return ''.join(parts)


def name_of(code):
    return next(s['name'] for s in states() if s['code'] == code)


def state_page(code, sname, rows, note, all_rows):
    up = '../../'
    low = code.lower()
    homes = [r for r in rows if r['kind'] == 'home']
    systems = [r for r in rows if r['kind'] == 'system']
    pinned = [r for r in homes if r.get('point') == 'street']
    count = len(homes) or (len(systems) and 'several')
    towns = sorted({r['city'] for r in homes if r.get('city')})
    hero = (f'<small>Veteran Resource Guide · {e(sname)}</small><h1>State veterans homes in {e(sname)}</h1>'
            f'<p>Long-term care run by {"the District" if code == "DC" else "the state"} for veterans, and in many homes their spouses: where each home is, its phone, '
            'the care it offers, who can apply, what it costs and how to apply, from the state’s own pages.</p>')
    body = []
    if rows:
        lead = (f'<p><strong>{len(homes)} state veterans home{"s" if len(homes) != 1 else ""} on file</strong>'
                + (f' in {", ".join(e(t) for t in towns[:-1])}{" and " if len(towns) > 1 else ""}{e(towns[-1])}' if towns else '')
                + '.' if homes else f'<p><strong>{e(sname)}’s homes are on file as one statewide listing</strong>, without each home’s street address.')
        body.append(lead + ' Each card shows only what the state publishes; where a figure is missing, the state did not post it.</p>')
    else:
        body.append(f'<p>{e(note)}</p>')
        body.append('<p>Nearby: <a href="../md/">Maryland</a> · <a href="../va/">Virginia</a></p>' if code == 'DC' else '')
    body.append('<div class="box"><h2 style="margin-top:0">Before you call</h2><ul>'
                f'<li>{icon("folder", up)}Have the veteran’s discharge papers (DD214) ready. Applications ask for them.</li>'
                f'<li>{icon("people", up)}The <a href="{up}counties/{low}/">county veterans service office</a> can help fill in the '
                'application and gather records, at no charge.</li>'
                f'<li>{icon("dollar", up)}Ask what the daily rate is, what VA pays toward it and whether there is a waiting list. Veterans '
                f'with low income who need daily help may also qualify for <a href="{up}va-pension-aid-attendance.html">VA pension with Aid '
                'and Attendance</a>.</li></ul></div>')
    if pinned:
        body.append(place_map.box('home-list', up + 'assets/map/', title=f'State veterans homes in {sname} on a map',
                                  label=f'Map of state veterans homes in {sname}. Every home on the map is also in the list.',
                                  legend=[('facility', 'Nursing or memory care home'), ('assisted', 'Assisted living or domiciliary')],
                                  privacy_href=up + 'privacy.html', street=True))
    if rows:
        body.append(f'<h2 id="homes">{icon("home", up)}The homes</h2>')
        body.append('<div id="home-list">' + ''.join(card(r, up) for r in systems + sorted(homes, key=lambda r: (r.get('city') or '', r['name'])))
                    + '</div>')
    body.append(f'<h2 id="more">{icon("signpost", up)}More help for {e(sname)} veterans and families</h2><ul>'
                f'<li><a href="{up}counties/{low}/">County veterans service offices in {e(sname)}</a></li>'
                f'<li><a href="{up}va-locations/{low}/">VA medical centers, clinics, Vet Centers and veterans cemeteries in {e(sname)}</a></li>'
                f'<li><a href="{up}va-pension-aid-attendance.html">VA pension and Aid and Attendance</a> · help paying for care</li>'
                + (f'<li><a href="{up}facilities.html">Every Ohio nursing home and assisted living facility</a></li>' if code == 'OH' else '')
                + f'<li><a href="{up}end-of-life-burial.html">End of life, hospice and burial benefits</a></li>'
                f'<li><a href="{up}survivors.html">Help for surviving spouses and families</a></li>'
                f'<li><a href="{MOBILITY_STATES}{slug(sname.replace("U.S.", "U S"))}.html">Disability and mobility help in {e(sname)}</a> '
                '<span class="small">(Mobility Talk: equipment, home changes, rides and benefits)</span></li>'
                f'<li><a href="../">State veterans homes in every state</a></li></ul>')
    srcs = sorted({(r['source_title'], r['source_url']) for r in rows})
    if srcs:
        body.append('<h2 id="sources">Sources</h2><p class="small">Each home’s facts come from the page named on its card. '
                    + ('Map pins sit on the street addresses the U.S. Census Geocoder matched; a home it could not match has no pin. '
                       if pinned else '') + 'States change rates, beds and rules; the linked page is the final word.</p><ul class="small">'
                    + ''.join(f'<li><a href="{e(u)}" rel="noopener">{e(t)}</a></li>' for t, u in srcs) + '</ul>')
    title = f'{sname} state veterans homes: addresses, phones, cost | Veteran Resource Guide'
    if len(title) > 70:
        title = f'{sname} state veterans homes | Veteran Resource Guide'
    desc = (f'Every state veterans home in {sname} on file: address, phone, nursing and memory care, who can apply, cost and how to '
            'apply, from the state’s own pages.' if rows else f'State veterans homes and long-term care options for {sname} veterans.')
    crumbs = [('Veteran Resource Guide', up), ('State veterans homes', '../'), (sname, None)]
    html = county_page(title, desc, page_path(code), crumbs, hero, ''.join(body), 2, head=structured(rows, code), style=EXTRA)
    if pinned:
        html = html.replace('</body>', place_map.script(ROOT) + '</body>', 1)
    return fix_footer(html)


def structured(rows, code):
    items = [{'@type': 'ListItem', 'position': i + 1, 'item': {
        '@type': 'MedicalOrganization', 'name': r['name'],
        **({'telephone': r['phone']} if r.get('phone') else {}),
        **({'address': r['address']} if r.get('street') else {}),
        'url': BASE_URL + f'{FOLDER}/{code.lower()}/#{r["record_id"]}'}} for i, r in enumerate(rows)]
    if not items:
        return ''
    data = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'State veterans homes in {name_of(code)}',
            'itemListElement': items}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def fix_footer(html):
    return html.replace('subject=County%20veterans%20office%20correction', 'subject=State%20veterans%20home%20correction')


def hub(by_state):
    up = '../'
    rows = []
    for s in sorted(states(), key=lambda s: s['name']):
        mine = by_state.get(s['code'], [])
        homes = [r for r in mine if r['kind'] == 'home']
        towns = sorted({r['city'] for r in homes if r.get('city')})
        n = (f'{len(homes)}' if homes else 'Statewide system' if mine else 'None on file')
        rows.append(f'<tr><th scope="row"><a href="{s["code"].lower()}/">{e(s["name"])}</a></th><td>{n}</td>'
                    f'<td>{e(", ".join(towns)) if towns else "See the state page"}</td></tr>')
    total = sum(1 for v in by_state.values() for r in v if r['kind'] == 'home')
    with_homes = sum(1 for v in by_state.values() if v)
    hero = ('<small>Veteran Resource Guide</small><h1>State veterans homes in every state</h1>'
            '<p>Nursing, memory and residential care run by each state for veterans, with the address, phone, who can apply, '
            'cost and how to apply for each home.</p>')
    body = (f'<p><strong>{total} homes in {with_homes} states</strong> are on file, each read from the state veterans agency’s own '
            'pages. Choose a state.</p>'
            '<div class="box"><h2 style="margin-top:0">How state veterans homes work</h2><ul>'
            f'<li>{icon("flag", up)}Each state runs its own homes and sets its own rules for service, discharge, residency and care needs. '
            'Most ask that the veteran live in the state; a few do not. The state page shows each home’s published rules.</li>'
            f'<li>{icon("people", up)}Many homes also take spouses, and some take Gold Star parents. Ask the home.</li>'
            f'<li>{icon("doc-check", up)}A <a href="{up}counties/">county veterans service office</a> can help with the application at no charge.</li>'
            '</ul></div>'
            '<table><caption class="small" style="text-align:left;caption-side:top">State veterans homes on file, by state</caption>'
            '<thead><tr><th scope="col">State</th><th scope="col">Homes</th><th scope="col">Towns</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table>'
            f'<h2>More help in this guide</h2><ul><li><a href="{up}va-pension-aid-attendance.html">VA pension and Aid and Attendance</a></li>'
            f'<li><a href="{up}va-locations/">VA locations in every state</a></li><li><a href="{up}counties/">County veterans service offices</a></li>'
            f'<li><a href="{up}end-of-life-burial.html">End of life, hospice and burial benefits</a></li></ul>')
    title = 'State veterans homes in every state | Veteran Resource Guide'
    desc = (f'Find a state veterans home: {total} homes in {with_homes} states with address, phone, nursing and memory care, who can '
            'apply, cost and how to apply.')
    return fix_footer(county_page(title, desc, f'{FOLDER}/index.html', [('Veteran Resource Guide', up), ('State veterans homes', None)],
                                  hero, body, 1, style=EXTRA))


# ---------------------------------------------------------------- county pages and state guides
def distance(d):
    return 'under 1 mile' if d < 1 else f'about {round(d)} mile{"" if round(d) == 1 else "s"}'


def county_blocks(rows, notes, root=ROOT):
    """{county page path: section} for every county page in a state with a home or a note on file."""
    from build_county_pages import FOLDER as COUNTIES
    points = load_points(root)
    by_state = {}
    for r in rows:
        by_state.setdefault(r['state'], []).append(r)
    out = {}
    for s in states():
        code = s['code']
        mine, note = by_state.get(code, []), notes.get(code)
        if not mine and not note:
            continue
        low = code.lower()
        for rec in json.loads((root / s['offices']).read_text()):
            name = label(rec)
            path = f'{COUNTIES}/{low}/{slug(name)}.html'
            here = (points.get(code) or {}).get(rec['county'])
            homes = [r for r in mine if r['kind'] == 'home']
            ranked = sorted(((miles(here[:2], (r['lat'], r['lon'])) if here and r.get('point') else None, r['name'], r) for r in homes),
                            key=lambda t: (t[0] is None, t[0] or 0, t[1]))
            items = []
            for d, _, r in ranked[:3]:
                items.append(f'<li>{icon("home", "../../")}<a href="../../{FOLDER}/{low}/#{e(r["record_id"])}">{e(r["name"])}</a>'
                             + (f', {e(r["city"])}' if r.get('city') else '') + (f' · {distance(d)}' if d is not None else '')
                             + (f' · {tel(r["phone"])}' if r.get('phone') else '') + '</li>')
            for r in (x for x in mine if x['kind'] == 'system'):
                items.append(f'<li>{icon("home", "../../")}<a href="../../{FOLDER}/{low}/#{e(r["record_id"])}">{e(r["name"])}</a>'
                             + (f' · {tel(r["phone"])}' if r.get('phone') else '') + '</li>')
            more = len(homes) - min(len(homes), 3)
            if items:
                text = (f'<p>Long-term care run by {e(s["name"])} for veterans. Nearest first:</p>' if any(t[0] is not None for t in ranked[:3])
                        else f'<p>Long-term care run by {e(s["name"])} for veterans:</p>')
                foot = (f'<p class="small">Straight-line miles from the approximate middle of {e(name)} to each home’s street address, or '
                        'to the middle of its ZIP code where the address could not be mapped; not driving miles. Each home sets its own rules '
                        f'for residency, service and care needs. <a href="../../{FOLDER}/{low}/">'
                        + (f'All {len(homes)} homes in {e(s["name"])}' if more else f'Every state veterans home in {e(s["name"])}')
                        + '</a>, with who can apply, cost and how to apply.</p>')
                body = f'<ul class="vz-ilist">{"".join(items)}</ul>' + foot
            else:
                text, body = f'<p>{e(note)}</p>', f'<p><a href="../../{FOLDER}/">State veterans homes in every state</a></p>'
            out[path] = (f'<section aria-labelledby="svh-h"><h2 id="svh-h">State veterans homes for {e(name)}</h2>{text}{body}</section>')
    return out


def guide_links(rows, notes):
    by_state = {}
    for r in rows:
        by_state.setdefault(r['state'], []).append(r)
    out = {}
    for s in states():
        mine = by_state.get(s['code'], [])
        homes = [r for r in mine if r['kind'] == 'home']
        what = (f'{len(homes)} home{"s" if len(homes) != 1 else ""}' if homes else 'the statewide system' if mine else 'where to look')
        out[s['code']] = (f'<p id="state-homes-link"><a href="{FOLDER}/{s["code"].lower()}/">State veterans homes in {e(s["name"])}</a>'
                          f' · {what}, with address, phone, who can apply and cost.</p>')
    return out


def outputs(root=ROOT):
    """(pages and data file, sitemap URLs, county page blocks, state guide links)."""
    rows, notes = records(root)
    by_state = {}
    for r in rows:
        by_state.setdefault(r['state'], []).append(r)
    out = {PUBLIC: public_json(rows, notes), f'{FOLDER}/index.html': hub(by_state)}
    urls = [BASE_URL + f'{FOLDER}/']
    for s in states():
        out[page_path(s['code'])] = state_page(s['code'], s['name'], by_state.get(s['code'], []), notes.get(s['code']), rows)
        urls.append(BASE_URL + f'{FOLDER}/{s["code"].lower()}/')
    return out, urls, county_blocks(rows, notes, root), guide_links(rows, notes)


def geocode_queries():
    """The street addresses to send to the Census Geocoder (scripts/geocode_state_homes.py)."""
    rows, _ = records()
    return sorted({query(r) for r in rows if query(r)})


if __name__ == '__main__':
    pages, urls, blocks, links = outputs()
    rows, _ = records()
    print(len(pages), 'files,', len(urls), 'URLs,', len(blocks), 'county blocks,', sum(r['kind'] == 'home' for r in rows), 'homes,',
          sum(r.get('point') == 'street' for r in rows), 'pinned')
