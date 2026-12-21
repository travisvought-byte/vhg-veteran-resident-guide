#!/usr/bin/env python3
"""One static page per county veterans office, so each county has its own address.

Search engines and Google Ad Grants ads need a page that answers "[county] veterans service office" on
its own, without choosing from a menu. Every page is built from the same county office files the state
guides use (states/registry.json -> data/public/*-county-veterans-offices.json), so a correction to a
county's data changes its page on the next build. Nothing here is new research.

Outputs:
  counties/index.html                every state, linking to its county list
  counties/<st>/index.html           every county in one state
  counties/<st>/<county>.html        one county's office, with crisis and housing lines and next steps

Featured local partners (data/local-partners.json) show on their county's page only once their status is
"featured". The page says a partner is featured with its agreement only when its entry has "agreed": true.
"proposed" entries never show. Pages with no featured
partner are byte-for-byte what they were before partners existed.

Every county page also lists the VA medical center, clinics, Vet Center, benefits office and veterans cemetery
nearest the county (data/public/va-facilities/, measured in straight-line miles from the county's approximate middle
in data/public/us-county-points.json), the area agency on aging that names the county in its service area (the
state's regional referrals), and, outside the states whose programs page sorts by county (Ohio), the published
programs in data/opportunities/ that name the county. A county page is kept out of search (noindex, no sitemap) only
when it has none of that and its office phone is shared with other counties.

Every county page ends with the highlighted local nonprofits slot (scripts/featured_nonprofits.py): confirmed
registered 501(c)(3) entries for that county from data/featured-nonprofits.json, then one line inviting others to ask.
"""
import html
import json
import math
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urljoin

from visuals import icon, stylesheet
import family_states
import featured_nonprofits
import sister_routes

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://guide.vethomeguard.org/'
FOLDER = 'counties'
# Sister guides, linked from every county page so each county's help sits one click apart across the family of sites.
# Yoga Mom Talk builds a page for (nearly) every county with the same slug; Mobility Talk and Find Bingo have state pages.
YMT_ROOT = 'https://www.yogamomtalk.com/states/'
MOBILITY_ROOT = 'https://mobilitytalk.org/states/'
# Nina's Map has a page for every state and D.C., with the same slug as Mobility Talk's.
NINA_ROOT = 'https://ninas-map.com/states/'
FINDBINGO_ROOT = 'https://www.findbingo.org/'
BINGO_LISTED = {'times', 'licenses', 'starter', 'ohio_finder'}



def street_text(address, state=''):
    """A published street address, read from its street number on, or '' (December 19, 2026).

    A post office box, a mailing address and a line saying there is no local office give none. The same rule as
    directionsURL in assets/guide-runtime.js, which draws the link on each state page's office card.
    """
    parts = [re.sub(r'\s+', ' ', p).strip() for p in re.sub(r'\([^)]*\)', ' ', str(address or '')).split(',')]
    parts = [re.sub(r'^[A-Za-z ]+ office:\s*(?=\d)', '', p, flags=re.I) for p in parts if p]
    mail = next((i for i, p in enumerate(parts) if re.match(r'mail(?:ing)?\b', p, re.I)), None)
    kept = [p for p in (parts if mail is None else parts[:mail])
            if not re.match(r'(?:P\.?\s*O\.?\s*(?:Box|Drawer)|Box)\b', p, re.I)]
    start = next((i for i, p in enumerate(kept) if re.match(r'(?:#|[NSEW])?\d+[A-Za-z]?(?:-\w+)?\s+\S', p)), None)
    if start is None or len(kept) - start < 2:
        return ''
    text = ', '.join(kept[start:])
    if state and not re.search(r'\b[A-Z]{2}(?:\s+\d{5}(?:-\d{4})?)?$', text):
        text += ', ' + state
    return text


def directions_url(address, state=''):
    """A map link with directions to a published street address, or '' (see street_text)."""
    text = street_text(address, state)
    return 'https://www.google.com/maps/dir/?api=1&destination=' + quote(text, safe='') if text else ''


def map_url(address, state=''):
    """The same street address on OpenStreetMap (December 21, 2026), or '' when there is no street address."""
    text = street_text(address, state)
    return 'https://www.openstreetmap.org/search?query=' + quote(text, safe='') if text else ''


def postal_address(address, state=''):
    """schema.org PostalAddress for a street address that ends "town, ST 12345", else the address as published."""
    text = street_text(address, state)
    m = re.match(r'^(.+),\s*([^,]+?),\s*([A-Z]{2})(?:\s+(\d{5}(?:-\d{4})?))?$', text)
    if not m:
        return address
    out = {'@type': 'PostalAddress', 'streetAddress': m[1], 'addressLocality': m[2], 'addressRegion': m[3]}
    if m[4]:
        out['postalCode'] = m[4]
    out['addressCountry'] = 'US'
    return out


def e(text):
    return html.escape(str(text or ''), quote=True)


def slug(name):
    s = name.lower().replace('&', ' and ').replace('’', '').replace("'", '').replace('.', '')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def label(record):
    """The county's full name as people search for it: Delaware County, Acadia Parish, Alexandria City."""
    name, kind = record['county'].strip(), record.get('county_type', 'county')
    if kind == 'parish':
        return name if name.endswith('Parish') else name + ' Parish'
    if kind in ('borough', 'census_area', 'city_and_county', 'independent_city', 'statewide'):
        return name
    if re.search(r'\b(County|City|Borough|Parish)$', name):
        return name
    return name + ' County'


def tel(number):
    digits = re.sub(r'\D', '', number.split('x')[0].split('ext')[0])
    if len(digits) == 10:
        digits = '1' + digits
    return f'<a href="tel:+{digits}">{e(number)}</a>' if len(digits) == 11 else e(number)


def when(iso):
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
              'October', 'November', 'December']
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', iso or '')
    return f'{months[int(m[2]) - 1]} {int(m[3])}, {m[1]}' if m else e(iso)


STYLE = (':root{--navy:#183449;--green:#335947;--paper:#f5f3ed;--line:#d9dfda;--gold:#bb8e36}*{box-sizing:border-box}'
         'body{margin:0;background:var(--paper);color:#20313a;font:17px/1.55 system-ui,sans-serif}'
         'header{background:var(--navy);color:#fff;padding:32px max(24px,calc((100vw - 960px)/2))}'
         'header a{color:#fff}header small{color:#e7cc88;letter-spacing:2px;text-transform:uppercase}'
         # The breadcrumb sits on the navy header: light text there, not the grey meant for the paper below.
         'header .small{color:#e3eaed}'
         'h1{font:700 clamp(28px,5vw,42px)/1.15 Georgia,serif;margin:10px 0}header p{color:#e3eaed;max-width:760px}'
         'main{max-width:1008px;margin:auto;padding:24px}h2{font:700 24px/1.25 Georgia,serif;color:var(--navy);margin:26px 0 10px}'
         'a{color:#215b76;text-underline-offset:3px}article{background:#fff;border:1px solid var(--line);border-radius:9px;padding:22px;margin:14px 0}'
         '.office{border-top:4px solid var(--gold)}.phone{font-size:22px;font-weight:700;margin:6px 0}.meta,.small{font-size:15px;color:#52665c}'
         '.notice{background:#fff4dc;border:1px solid #e8cf93;border-radius:9px;padding:16px 20px}'
         '.button{display:inline-block;background:var(--green);color:#fff;padding:11px 18px;border-radius:6px;text-decoration:none;font-weight:650}'
         'ul.cols{columns:3 220px;padding-left:18px}ul.cols li{margin:4px 0;break-inside:avoid}'
         'footer{max-width:1008px;margin:auto;padding:12px 24px 40px;font-size:15px;color:#52665c}'
         # A navy ring with a gold halo, so focus shows on the light paper and on the navy header alike.
         ':focus-visible{outline:3px solid #183449;outline-offset:2px;box-shadow:0 0 0 6px #f2c94c}')


PARTNER_STYLE = ('.partner{border-top:4px solid var(--green)}.partner h3{font:700 21px/1.3 Georgia,serif;color:var(--navy);margin:0 0 6px}'
                 '.partner-label{display:flex;align-items:center;gap:10px}.partner-label svg{flex:none;width:34px;height:34px}'
                 '.partner .button{margin-top:4px}')

# A decorative symbol: a white star in a green circle. The heading beside it carries the meaning, so it is hidden
# from screen readers and never takes focus.
PARTNER_ICON = ('<svg aria-hidden="true" focusable="false" viewBox="0 0 34 34"><circle cx="17" cy="17" r="16" fill="#335947"/>'
                '<polygon fill="#fff" points="17.0,8.1 19.5,14.2 26.0,14.7 21.0,18.9 22.6,25.3 17.0,21.8 11.4,25.3 '
                '13.0,18.9 8.0,14.7 14.5,14.2"/></svg>')

PARTNER_KEYS = ('id', 'name', 'state', 'counties', 'status', 'blurb', 'website', 'reviewed_on')


def load_partners(root=ROOT):
    """Featured partners by (state code, county name as in the office file). Proposed ones are left out."""
    path = root / 'data/local-partners.json'
    if not path.is_file():
        return {}
    found = {}
    for p in json.loads(path.read_text())['partners']:
        if p['status'] != 'featured':
            continue
        for county in p['counties']:
            found.setdefault((p['state'].upper(), county.lower()), []).append(p)
    return found


def partner_section(partners, name):
    many = len(partners) > 1
    parts = [f'<section aria-labelledby="partner-h"><h2 id="partner-h" class="partner-label">{PARTNER_ICON}'
             f'Featured local partner{"s" if many else ""}</h2>']
    for p in partners:
        parts.append(f'<article class="partner"><h3>{e(p["name"])}</h3><p>{e(p["blurb"])}</p>')
        if p.get('phone'):
            parts.append(f'<p>Call {tel(p["phone"])}</p>')
        parts.append(f'<p><a class="button" href="{e(p["website"])}" rel="noopener">Visit {e(p["name"])}</a></p>'
                     f'<p class="meta">An independent nonprofit serving {e(name)}'
                     + (', featured here with its agreement' if p.get('agreed') else '')
                     + f'. Veteran Home Guardians does not run it. Checked {when(p["reviewed_on"])}.</p></article>')
    parts.append('</section>')
    return ''.join(parts)


def page(title, description, path, crumbs, hero, body, depth, robots='', head='', style=''):
    up = '../' * depth
    canonical = BASE_URL + path.removesuffix("index.html")  # folder pages: the address the sitemap lists
    trail = ' › '.join(f'<a href="{e(href)}">{e(text)}</a>' if href else e(text) for text, href in crumbs)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{e(title)}</title>\n<meta name="description" content="{e(description)}">\n'
            f'<link rel="canonical" href="{e(canonical)}">\n'
            + (f'<meta name="robots" content="{e(robots)}">\n' if robots else '')
            + 
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">'
            f'<meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(canonical)}">'
            f'<meta property="og:image" content="{BASE_URL}assets/vhg-logo.png">\n'
            f'<link rel="icon" href="{up}favicon.ico"><style>{STYLE}{style}</style>{head}'
            + (stylesheet(up) if 'class="vi"' in body else '') + '</head>\n'
            f'<body><header><nav aria-label="Breadcrumb" class="small">{trail}</nav>{hero}</header>\n'
            f'<main id="main">{body}</main>\n'
            '<footer><p>Free from <a href="https://www.vethomeguard.org/about.html">Veteran Home Guardians</a>, an independent '
            '501(c)(3) nonprofit (EIN 33-4637180) that visits isolated veterans and publishes free guides. It is not part of the '
            'U.S. Department of Veterans Affairs. Contacts come from the official or published sources named on each page and are '
            'not telephone-confirmed. Report a change: <a href="mailto:travis@vethomeguard.org?subject=County%20veterans%20office%20correction">'
            f'travis@vethomeguard.org</a>.</p><p><a href="{up}">Veteran Resource Guide</a> · <a href="{up}{FOLDER}/">All states</a> · '
            f'<a href="{up}privacy.html">Privacy</a></p></footer>\n'
            f'<script defer src="{up}assets/analytics.js"></script></body></html>\n')


def urgent(state_name):
    return ('<section class="notice" aria-labelledby="now"><h2 id="now" style="margin-top:0">Need help now?</h2>'
            '<p><strong>Crisis:</strong> call <a href="tel:988">988</a> and press 1 for the Veterans Crisis Line, or text '
            '<a href="sms:838255">838255</a>. In immediate danger, call <a href="tel:911">911</a>.</p>'
            '<p><strong>Homeless or about to lose housing:</strong> call <a href="tel:+18774243838">877-424-3838</a>, the VA '
            'National Call Center for Homeless Veterans, any time, day or night.</p></section>')


def place_links(address, state, tag='p'):
    """Directions and an OpenStreetMap view for a published street address; nothing for a post office box."""
    url = directions_url(address, state)
    if not url:
        return ''
    return (f'<{tag} class="directions"><a href="{e(url)}" rel="noopener">Directions to this office</a>'
            f' · <a href="{e(map_url(address, state))}" rel="noopener">See it on OpenStreetMap</a></{tag}>')


def source_lines(r):
    """Every source the card's details came from, each with the date it was actually checked (December 21, 2026).

    The office's listing first, then, where the record keeps them, the page its street address, hours or other details
    came from and the page that names the person to ask for. Each line shows its own date, so the sitemap's lastmod
    (the newest date a page shows) moves only when one of them is checked again."""
    lines = [f'Source: <a href="{e(r["source_url"])}" rel="noopener">{e(r["source_title"])}</a>, '
             f'checked {when(r["reviewed_on"])}.']
    if r.get('details_source_url') and r.get('details_reviewed_on'):
        if r['details_source_url'] == r['source_url']:
            lines.append(f'Office details from the same source, checked {when(r["details_reviewed_on"])}.')
        else:
            lines.append(f'Office details: <a href="{e(r["details_source_url"])}" rel="noopener">official listing</a>, '
                         f'checked {when(r["details_reviewed_on"])}.')
    ev = r.get('address_evidence') or {}
    if r.get('address') and ev.get('source_url') and ev.get('reviewed_on'):
        lines.append(f'Street address: <a href="{e(ev["source_url"])}" rel="noopener">{e(ev.get("source_title") or "official listing")}</a>, '
                     f'checked {when(ev["reviewed_on"])}.')
    if r.get('contact_first_name') and r.get('contact_reviewed_on'):
        where = r.get('contact_source_url')
        named = (f'<a href="{e(where)}" rel="noopener">official listing</a>' if where and where != r['source_url']
                 else 'the source above')
        lines.append(f'Name to ask for: {named}, checked {when(r["contact_reviewed_on"])}.')
    return ' '.join(lines)


def more_offices(r, name, st=''):
    """Other offices and numbers the office's sources publish for the county: branch offices first (the record's
    own source), then other published numbers, each linking the page it came from. Names of people are never shown."""
    state = r.get('state') or st
    items = []
    for o in r.get('other_offices') or []:
        line = f'<li><strong>{e(o.get("place") or "Another office")}</strong>'
        if o.get('phone'):
            line += f' · {tel(o["phone"])}'
        if o.get('address'):
            line += f'<br>{e(o["address"])}'
        if o.get('schedule') or o.get('hours'):
            line += f'<br><span class="small">Hours: {e(o.get("schedule") or o.get("hours"))}</span>'
        if o.get('note'):
            line += f'<br><span class="small">{e(o["note"])}</span>'
        links = place_links(o.get('address'), state, 'span')
        items.append(line + (f'<br>{links}' if links else '') + '</li>')
    for key in ('alternate_offices', 'published_alternate_offices', 'published_alternate_contacts'):
        for o in r.get(key) or []:
            if not o.get('phone'):
                continue
            line = f'<li><strong>{e(o.get("organization") or o.get("label") or "Also published")}</strong> · {tel(o["phone"])}'
            if o.get('source_url'):
                line += f' <span class="small">(<a href="{e(o["source_url"])}" rel="noopener">source</a>'
                line += f', checked {when(o["reviewed_on"])})</span>' if o.get('reviewed_on') else ')</span>'
            items.append(line + '</li>')
    if not items:
        return ''
    return (f'<section aria-labelledby="more-offices"><h2 id="more-offices">Other offices and numbers for {e(name)}</h2>'
            f'<ul>{"".join(items)}</ul></section>')


def office_card(r, name, sharing=1, in_state=0, unit='counties', sname=''):
    """sharing: how many of the state's offices list this phone; in_state: how many the state has."""
    org = r.get('organization') or f'{name} veterans service office'
    parts = [f'<article class="office"><h2 style="margin-top:0">{e(org)}</h2>']
    parts.append(f'<p class="phone">{tel(r["phone"])}</p>')
    if r.get('contact_first_name'):
        # Owner decision, Dec 14, 2026: name the person to ask for, first name only, where the official source lists one.
        parts.append(f'<p class="ask-for"><span aria-hidden="true">&#128100; </span>Ask for: <strong>{e(r["contact_first_name"])}</strong></p>')
    # Said plainly, so nobody calls expecting a desk in their own county.
    if sharing > 1 and sharing == in_state:
        parts.append(f'<p class="small"><strong>This is a statewide number, not a local {e(name)} office.</strong> '
                     f'The same line answers for all {in_state} {e(sname)} {unit}.</p>')
    elif sharing > 1:
        parts.append(f'<p class="small"><strong>This number is shared:</strong> it serves {sharing} {e(sname)} {unit}, '
                     f'{e(name)} among them, so it is not a desk for {e(name)} alone.</p>')
    for other in r.get('other_phones') or []:
        parts.append(f'<p>Also: {tel(other)}</p>')
    if r.get('address'):
        parts.append(f'<p>{e(r["address"])}</p>')
        parts.append(place_links(r['address'], r.get('state') or ''))
    if r.get('hours'):
        parts.append(f'<p><strong>Hours:</strong> {e(r["hours"])}</p>')
    if r.get('email'):
        parts.append(f'<p>Email: <a href="mailto:{e(r["email"])}">{e(r["email"])}</a></p>')
    if r.get('website'):
        parts.append(f'<p><a href="{e(r["website"])}" rel="noopener">Office website</a></p>')
    if r.get('note'):
        parts.append(f'<p class="small">{e(r["note"])}</p>')
    if r.get('directory_url'):
        # Where the state finds the local office by town or community, the card links the state's own list.
        parts.append(f'<p><a href="{e(r["directory_url"])}" rel="noopener">{e(r["directory_title"])}</a></p>')
    parts.append(f'<p class="meta">{source_lines(r)} Published numbers are not telephone-confirmed.</p></article>')
    return ''.join(parts)


def county_title(place, r):
    """A title that fits in a search result (60 characters), naming what people look for on the page."""
    base = f'{place} veterans service office'
    extras = ([': phone and hours', ': phone, hours'] if r.get('hours') else []) + (
        [': phone and address'] if r.get('address') else []) + [': phone number', '']
    return next((base + x for x in extras if len(base + x) <= 60), base)


def state_slug(name):
    return slug(name.replace('U.S.', 'U S'))


YMT_SLUG = {('tx', 'lasalle-county'): 'la-salle-county', ('il', 'dewitt-county'): 'de-witt-county', 'obrien-county': 'o-brien-county',
            'do-a-ana-county': 'dona-ana-county', 'charles-city': 'charles-city-county', 'james-city': 'james-city-county',
            'prince-georges-county': 'prince-george-s-county', 'queen-annes-county': 'queen-anne-s-county',
            'st-marys-county': 'st-mary-s-county'}


def nearby(code, sname, s, name, bingo):
    """Links to the same county or state on the sister guides: family help, disability help, Native help, bingo nights."""
    family = (f'{YMT_ROOT}{code}.html' if code == 'ct' else f'{YMT_ROOT}{code}/{YMT_SLUG.get((code, s), YMT_SLUG.get(s, s))}.html')
    where = e(sname) if code == 'ct' else e(name)
    items = [f'<li><a href="{family}">Help for moms and families in {where}</a> '
             '<span class="small">(Yoga Mom Talk: food, child care, health and baby supplies)</span></li>',
             f'<li><a href="{MOBILITY_ROOT}{state_slug(sname)}.html">Disability and mobility help in {e(sname)}</a> '
             '<span class="small">(Mobility Talk: equipment, home changes, rides and benefits)</span></li>',
             # Owner direction, November 28, 2026: guides link to each other by how visitors identify.
             f'<li><a href="{NINA_ROOT}{state_slug(sname)}.html">Native American, Alaska Native and Indigenous help in {e(sname)}</a> '
             '<span class="small">(Nina\'s Map: Native centers, health care, Nations and community)</span></li>']
    # Afromaps' page for the same state, at the address every guide's state list uses (scripts/family_states.py).
    afro = next(url for key, *_rest, url in family_states.state_links(code, sname, state_slug(sname)) if key == 'afro')
    items.append(f'<li><a href="{e(afro)}">Help for Black communities in {e(sname)}</a> '
                 '<span class="small">(Afromaps: organizing, land, funding and help)</span></li>')
    if sister_routes.territory(sname):
        # A U.S. territory: Mobility Talk has its page (and a Spanish one for Puerto Rico); Yoga Mom Talk and Nina's
        # Map have none (scripts/sister_routes.py).
        items = [f'<li><a href="{sister_routes.mobility_state(sname)}">Disability and mobility help in {e(sname)}</a> '
                 '<span class="small">(Mobility Talk: equipment, home changes, rides and benefits)</span></li>']
        spanish = sister_routes.MOBILITY_SPANISH.get(sister_routes.territory(sname))
        if spanish:
            items.append(f'<li><a href="{spanish}" hreflang="es" lang="es">Ayuda por discapacidad en {e(sname)}</a> '
                         '<span class="small">(Mobility Talk, en español)</span></li>')
    if bingo:
        items.append(f'<li><a href="{FINDBINGO_ROOT}{state_slug(sname)}/">Bingo nights in {e(sname)}</a> '
                     '<span class="small">(Find Bingo: many games are run by veterans posts)</span></li>')
    return f'<h2>More free help near {e(name)}</h2><ul>{"".join(items)}</ul>'


# Nearest VA locations: what each county page lists, nearest first. Mobile Vet Centers are left out: their listed
# address is where the van is kept, not a place to walk in.
CLINICS = {'Primary Care CBOC', 'Multi-Specialty CBOC', 'Health Care Center (HCC)'}
NEAREST = [
    ('VA medical center', 'medical', lambda r: r['classification'] == 'VA Medical Center (VAMC)', 1),
    ('VA clinic', 'medical', lambda r: r['kind'] == 'health' and r['classification'] in CLINICS, 2),
    ('Vet Center', 'chat', lambda r: r['kind'] == 'vet_center' and 'Mobile' not in r['name'], 1),
    # Regional offices only: many satellite desks sit on military bases or inside hospitals and are not walk-in offices.
    ('VA regional benefits office', 'doc', lambda r: r['kind'] == 'benefits' and r['classification'] == 'Regional Benefit Office', 1),
    ('Veterans cemetery', 'flag', lambda r: r['kind'] == 'cemetery'
     and r['classification'] in ('National Cemetery', 'State Cemetery'), 1),
]


def miles(a, b):
    """Straight-line (great-circle) miles between two (lat, lon) points."""
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def load_points(root=ROOT):
    path = root / 'data/public/us-county-points.json'
    return json.loads(path.read_text())['points'] if path.is_file() else {}


def load_va(root=ROOT):
    """Every VA location in every state file, each with the folder of its state's page, and the newest retrieval date."""
    rows, dates = [], []
    for path in sorted((root / 'data/public/va-facilities').glob('*.json')):
        data = json.loads(path.read_text())
        dates.append(data['source']['retrieved_on'])
        rows += [dict(r, folder=data['state'].lower()) for r in data['rows'] if r.get('lat') is not None]
    return rows, max(dates, default='')


def nearest_va(point, facilities):
    picks = []
    for what, ic, test, n in NEAREST:
        ranked = sorted((miles(point, (r['lat'], r['long'])), r['id'], r) for r in facilities if test(r))
        picks += [(what, ic, d, r) for d, _, r in ranked[:n]]
    return picks


def distance(d):
    return 'under 1 mile' if d < 1 else f'about {round(d)} mile{"" if round(d) == 1 else "s"}'


def va_section(name, sname, code, picks, retrieved):
    items = ''.join(
        f'<li>{icon(ic, "../../")}<strong>{e(what)}:</strong> <a href="../../va-locations/{r["folder"]}/#{e(r["id"])}">'
        f'{e(r["name"])}</a>, {e(r["city"])}, {e(r["state"])} · {distance(d)} · {tel(r["phone"])}</li>'
        for what, ic, d, r in picks)
    return (f'<section aria-labelledby="va-near"><h2 id="va-near">VA locations nearest {e(name)}</h2>'
            f'<ul class="vz-ilist">{items}</ul>'
            f'<p class="small">Straight-line miles from the approximate middle of {e(name)}, not driving miles; the nearest '
            f'one can be across a state line. From VA’s facility data, retrieved {when(retrieved)}. Hours and services '
            f'change, so call before you go. <a href="../../va-locations/{code}/">Every VA location in {e(sname)}</a>.</p></section>')


def load_aging(root, states):
    """Area agencies on aging by state code: the regional referrals the state guides use (Ohio's are in prototype-data.json)."""
    out = {}
    for state in states:
        path = root / f'data/public/{state["code"].lower()}-regional-referrals.json'
        rows = json.loads(path.read_text()) if path.is_file() else (
            json.loads((root / state['resources']).read_text()) if state.get('base') else [])
        out[state['code']] = [r for r in rows if r.get('regional_role') == 'aging_agency']
    return out


def aging_section(name, agencies):
    items = []
    for r in agencies:
        contact = r.get('public_contact') or {}
        line = f'<li><strong>{e(r.get("organization") or r["name"])}</strong>'
        if contact.get('phone'):
            line += f' · {tel(contact["phone"])}'
        if r.get('official_url'):
            line += f' · <a href="{e(r["official_url"])}" rel="noopener">Official listing</a>'
        if r.get('next_step'):
            line += f'<br><span class="small">{e(r["next_step"])}</span>'
        checked = (r.get('verification') or {}).get('last_reviewed_on')
        items.append(line + (f' <span class="small">Checked {when(checked)}.</span>' if checked else '') + '</li>')
    return (f'<section aria-labelledby="aging-h"><h2 id="aging-h">Aging and disability help for {e(name)}</h2>'
            f'<p>The area agency on aging that lists {e(name)} in its service area: meals, rides, caregiver support, '
            'help at home and Medicaid waiver screening for older and disabled people, veterans and spouses included. '
            'It serves a wider region, so say where you live when you call.</p>'
            f'<ul>{"".join(items)}</ul></section>')


def programs_section(name, county, code, sname, rows):
    """Published programs (scripts/build_opportunities.py) that name this county, and the state's full list."""
    from build_opportunities import FOLDER as OPP, short_id, where
    mine = [r for r in rows if r['scope'] in ('county', 'region') and county in (r.get('counties') or [])]
    more = (f'<p><a href="../../{OPP}/{code}/">Every veteran program, grant and event open in {e(sname)}</a>, '
            'with who can apply, deadlines and how to apply.</p>')
    if not mine:
        return more
    li = ''.join(f'<li><a href="../../{OPP}/{code}/{e(short_id(r))}.html">{e(r["name"])}</a> '
                 f'<span class="small">· {e(where(r, sname))}</span></li>' for r in mine)
    return (f'<section aria-labelledby="opps"><h2 id="opps">Programs, grants and events for {e(name)} veterans</h2>'
            f'<p>These name {e(name)}:</p><ul class="opp-rows">{li}</ul>{more}</section>')


NEARBY_OFFICES = 5


def nearby_offices(name, here, others, sname):
    """The veterans offices of the nearest other counties in the same state (December 21, 2026), measured between the
    counties' approximate middles. others: [(name, page, phone, point)] for every county of the state."""
    if not here:
        return ''
    ranked = sorted((miles(here, pt), n, page_, phone) for n, page_, phone, pt in others if pt and n != name)
    rows = ''.join(f'<li><a href="{e(page_)}">{e(n)}</a> · {tel(phone)} <span class="small">· {distance(d)} away</span></li>'
                   for d, n, page_, phone in ranked[:NEARBY_OFFICES])
    if not rows:
        return ''
    return (f'<section aria-labelledby="near-offices"><h2 id="near-offices">Veterans offices in counties near {e(name)}</h2>'
            f'<p>Each county office serves the people who live in its county. If you live near a county line or are '
            f'helping someone who lives elsewhere, these are the nearest other offices in {e(sname)}.</p>'
            f'<ul>{rows}</ul><p class="small">Straight-line miles between the approximate middles of the counties, '
            'not driving miles.</p></section>')


def structured(crumbs, path, org, r, place, st=''):
    """Breadcrumb and office details for search engines, from the same record the page shows."""
    here = BASE_URL + path
    trail = [{'@type': 'ListItem', 'position': i + 1, 'name': text, 'item': urljoin(here, href) if href else here}
             for i, (text, href) in enumerate(crumbs)]
    office = {'@context': 'https://schema.org', '@type': 'GovernmentOffice', 'name': org, 'telephone': r['phone'],
              'areaServed': {'@type': 'AdministrativeArea', 'name': place}, 'url': here}
    if r.get('address'):
        office['address'] = postal_address(r['address'], r.get('state') or st)
        if map_url(r['address'], r.get('state') or st):
            office['hasMap'] = map_url(r['address'], r.get('state') or st)
    if r.get('email'):
        office['email'] = r['email']
    if r.get('website'):
        office['sameAs'] = r['website']
    data = [{'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': trail}, office]
    return ''.join('<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace('</', '<\\/') + '</script>'
                   for d in data)


def guide_link(state, county):
    target = '' if state.get('base') else state['page']
    return f'{target}?county={quote(county)}'


def outputs(root=ROOT):
    states = json.loads((root / 'states/registry.json').read_text())
    bingo = {s['code'] for s in json.loads((root / 'data/public/bingo-states.json').read_text()) if s['coverage'] in BINGO_LISTED}
    partners = load_partners(root)
    nonprofits = featured_nonprofits.load(root)
    points = load_points(root)
    facilities, va_retrieved = load_va(root)
    aging = load_aging(root, states)
    from build_opportunities import REGIONS, load as load_programs
    programs = load_programs()
    out, urls, state_rows = {}, [], []
    for state in sorted(states, key=lambda s: s['name']):
        code, sname = state['code'].lower(), state['name']
        records = json.loads((root / state['offices']).read_text())
        rows, used = [], set()
        # A number several counties share is a regional or statewide office. Such a page is kept out of search
        # (noindex, no sitemap) only when nothing else on it is the county's own; the nearest VA locations, measured
        # from the county's own point, are.
        shared = Counter(r['phone'] for r in records)
        kind = 'parishes' if code == 'la' else 'counties and areas' if code in ('ak', 'va') else 'counties'
        state_points = points.get(state['code']) or {}
        others = [(label(r), f'{slug(label(r))}.html', r['phone'], (state_points.get(r['county']) or [None, None])[:2])
                  for r in records]
        others = [(n, pg, ph, tuple(pt) if pt[0] is not None else None) for n, pg, ph, pt in others]
        for r in sorted(records, key=lambda r: label(r)):
            name = label(r)
            s = slug(name)
            if s in used:
                raise ValueError(f'{code}: two counties share the address {s}')
            used.add(s)
            path = f'{FOLDER}/{code}/{s}.html'
            place = name if r.get('county_type') == 'statewide' else f'{name}, {sname}'
            title = county_title(place, r)
            point = (points.get(state['code']) or {}).get(r['county'])
            picks = nearest_va(point[:2], facilities) if point and facilities else []
            desc = (f'Free help for veterans and families in {place}: the veterans service office phone'
                    + (', address' if r.get('address') else '') + (' and hours' if r.get('hours') else '')
                    + (', the nearest VA medical center, clinics and Vet Center' if picks else '')
                    + ', and help with VA claims, pension, Aid and Attendance, survivor benefits and housing.')
            hero = (f'<small>Veteran Resource Guide · {e(sname)}</small><h1>Veterans help in {e(place)}</h1>'
                    f'<p>The veterans service office for {e(name)} helps veterans, survivors and families apply for the benefits '
                    'they have earned, at no charge.</p>')
            featured = partners.get((state['code'].upper(), r['county'].strip().lower()), [])
            agencies = [a for a in aging.get(state['code'], []) if r['county'] in (a.get('service_area') or [])]
            body = (office_card(r, name, shared[r['phone']], len(records), kind, sname)
                    + more_offices(r, name, state['code'].upper())
                    + (partner_section(featured, name) if featured else '')
                    + '<h2>What the office can help with</h2><ul class="vz-ilist">'
                    f'<li>{icon("doc-check", "../../")}Filing a VA disability compensation claim, or an increase, and gathering the records it needs</li>'
                    f'<li>{icon("dollar", "../../")}VA pension, including Aid and Attendance for veterans and survivors who need help with daily care</li>'
                    f'<li>{icon("flag", "../../")}Survivor benefits, burial and memorial benefits</li>'
                    f'<li>{icon("folder", "../../")}Getting military records, including a copy of the DD214</li>'
                    f'<li>{icon("medical", "../../")}Signing up for VA health care and finding local veterans programs</li></ul>'
                    '<p>Call ahead to confirm hours and what to bring. A veterans service office will never charge you to file a VA claim.</p>'
                    + (va_section(name, sname, code, picks, va_retrieved) if picks else '')
                    + (aging_section(name, agencies) if agencies else '')
                    + urgent(sname)
                    + f'<h2>More help in {e(sname)}</h2><p>The full guide for {e(sname)} lists state veterans programs, VA health care, '
                    'aging and caregiver support, long-term care and housing help, with this county already chosen.</p>'
                    f'<p><a class="button" href="../../{e(guide_link(state, r["county"]))}">Open the {e(sname)} guide for {e(name)}</a></p>'
                    # Ohio's county pages get their programs block from scripts/build_opportunities.py (sorted by region).
                    + (programs_section(name, r['county'], code, sname, programs[state['code']])
                       if state['code'] in programs and state['code'] not in REGIONS else '')
                    + nearby_offices(name, tuple(point[:2]) if point else None, others, sname)
                    + nearby(code, sname, s, name, state['code'] in bingo)
                    + f'<p><a href="./">Every county in {e(sname)}</a></p>'
                    + featured_nonprofits.block(nonprofits.get((state['code'].upper(), featured_nonprofits.county_key(r['county']))), name))
            crumbs = [('Veteran Resource Guide', '../../'), ('All states', '../'), (sname, './'), (name, None)]
            own = shared[r['phone']] == 1 or bool(picks)
            org = r.get('organization') or f'{name} veterans service office'
            out[path] = page(title, desc, path, crumbs, hero, body, 2, robots='' if own else 'noindex,follow',
                             head=structured(crumbs, path, org, r, place, state['code'].upper()), style=PARTNER_STYLE if featured else '')
            if own:
                urls.append(BASE_URL + path)
            rows.append(f'<li><a href="{e(s)}.html">{e(name)}</a></li>')
        path = f'{FOLDER}/{code}/index.html'
        hero = (f'<small>Veteran Resource Guide</small><h1>Veterans service offices in {e(sname)}</h1>'
                f'<p>Choose your {"parish" if code == "la" else "county"} for its local veterans office phone and next steps.</p>')
        body = (f'<h2>{e(sname)} {kind}</h2><ul class="cols">{"".join(rows)}</ul>'
                f'<p><a href="../../{e("" if state.get("base") else state["page"])}">The full {e(sname)} veteran guide</a></p>' + urgent(sname))
        out[path] = page(f'{sname} county veterans service offices | Veteran Resource Guide',
                         f'Local veterans service office contacts for every {kind[:-1] if kind.endswith("s") else kind} in {sname}, with free help on VA claims, pension, survivor benefits and housing.',
                         path, [('Veteran Resource Guide', '../../'), ('All states', '../'), (sname, None)], hero, body, 2)
        urls.append(BASE_URL + f'{FOLDER}/{code}/')
        state_rows.append(f'<li><a href="{code}/">{e(sname)}</a></li>')
    path = f'{FOLDER}/index.html'
    hero = ('<small>Veteran Resource Guide</small><h1>Find your county veterans service office</h1>'
            '<p>Every state and the District of Columbia. Choose a state, then your county.</p>')
    out[path] = page('County veterans service offices in every state | Veteran Resource Guide',
                     'Find the local veterans service office for any county in the United States: free help with VA claims, pension, survivor benefits and housing.',
                     path, [('Veteran Resource Guide', '../'), ('All states', None)], hero,
                     f'<ul class="cols">{"".join(state_rows)}</ul>' + urgent(''), 1)
    urls.insert(0, BASE_URL + f'{FOLDER}/')
    return out, urls


if __name__ == '__main__':
    pages, urls = outputs()
    print(len(pages), 'pages,', len(urls), 'sitemap URLs')
