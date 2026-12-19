#!/usr/bin/env python3
"""One page per state listing its VA medical centers, clinics, Vet Centers, benefits offices and cemeteries.

Built from data/public/va-facilities/<st>.json, which scripts/mining/va_listings.py makes from the VA Facilities API.
A state appears here only once its file exists, so states are added one batch at a time.

Outputs:
  va-locations/index.html the states that have a VA locations page
  va-locations/<st>/index.html     every VA location in one state, grouped by kind and sorted by city
"""
import json
from pathlib import Path

from build_county_pages import BASE_URL, STYLE, directions_url, e, tel, urgent, when
from visuals import count_bars, stylesheet

ROOT = Path(__file__).resolve().parents[1]
FOLDER = 'va-locations'
DATA = ROOT / 'data' / 'public' / 'va-facilities'
SECTIONS = [
    ('health', 'VA medical centers and clinics', 'Health care for enrolled veterans: primary care, mental health, '
     'specialty care and, at medical centers, emergency and hospital care.'),
    ('vet_center', 'Vet Centers', 'Free, confidential counseling for combat veterans, service members, Guard and '
     'Reserve, military sexual trauma survivors and their families. No VA health enrollment is needed.'),
    ('benefits', 'VA benefits offices', 'Help with disability claims, pension, education, home loans and Veteran '
     'Readiness and Employment. Many are satellite desks; call first.'),
    ('cemetery', 'Veterans cemeteries', 'National and state veterans cemeteries: burial eligibility, '
     'pre-need planning and gravesite locations.'),
]
# A symbol for each kind, in the by-kind chart at the top of a state's page (scripts/visuals.py).
KIND_ICON = {'health': 'medical', 'vet_center': 'chat', 'benefits': 'doc', 'cemetery': 'flag'}
SHORT = {'health': 'Medical centers and clinics', 'vet_center': 'Vet Centers', 'benefits': 'Benefits offices', 'cemetery': 'Veterans cemeteries'}
NOUN = {'health': 'medical centers and clinics', 'vet_center': 'Vet Centers', 'benefits': 'benefits offices',
        'cemetery': 'cemeteries'}


def files():
    return sorted(DATA.glob('*.json')) if DATA.exists() else []


def registry():
    return {s['code']: s for s in json.loads((ROOT / 'states/registry.json').read_text())}


def card(r):
    at = (f' data-lat="{r["lat"]:.5f}" data-lon="{r["long"]:.5f}"' if r.get('lat') is not None and r.get('long') is not None else '')
    parts = [f'<article class="office" id="{e(r["id"])}"{at}><h3 style="margin:0 0 4px;font-size:20px">{e(r["name"])}</h3>']
    if r.get('classification'):
        parts.append(f'<p class="meta" style="margin:0">{e(r["classification"])}</p>')
    parts.append(f'<p class="phone">{tel(r["phone"])}</p>')
    if r.get('mental_health_phone'):
        parts.append(f'<p>Mental health clinic: {tel(r["mental_health_phone"])}</p>')
    parts.append(f'<p>{e(r["address"])}, {e(r["city"])}, {e(r["state"])} {e(r["zip"])}</p>')
    # Directions to the address in VA's own data, opened in the visitor's map app (December 19, 2026).
    url = directions_url(f'{r["address"]}, {r["city"]}, {r["state"]} {r["zip"]}')
    if url:
        parts.append(f'<p class="directions"><a href="{e(url)}" rel="noopener">Directions</a></p>')
    if r.get('hours'):
        parts.append(f'<p><strong>Hours:</strong> {e(r["hours"])}</p>')
    if r.get('notice'):
        parts.append(f'<p class="notice" style="padding:8px 12px">{e(r["notice"])}</p>')
    if r.get('website'):
        parts.append(f'<p><a href="{e(r["website"])}" rel="noopener">VA page for this location</a></p>')
    parts.append('</article>')
    return ''.join(parts)


def page(title, description, path, crumbs, hero, body, depth):
    up = '../' * depth
    canonical = BASE_URL + path.replace('index.html', '')
    trail = ' › '.join(f'<a href="{e(href)}">{e(text)}</a>' if href else e(text) for text, href in crumbs)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{e(title)}</title>\n<meta name="description" content="{e(description)}">\n'
            f'<link rel="canonical" href="{e(canonical)}">\n'
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">'
            f'<meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(canonical)}">'
            f'<meta property="og:image" content="{BASE_URL}assets/vhg-logo.png">\n'
            f'<link rel="icon" href="{up}favicon.ico"><style>{STYLE}h3{{color:var(--navy)}}{NEAR_STYLE}</style>'
            + (stylesheet(up) if 'class="vi"' in body else '') + '</head>\n'
            f'<body><header><nav aria-label="Breadcrumb" class="small">{trail}</nav>{hero}</header>\n'
            f'<main id="main">{body}</main>\n'
            '<footer><p>Free from <a href="https://www.vethomeguard.org/about.html">Veteran Home Guardians</a>, an independent '
            '501(c)(3) nonprofit (EIN 33-4637180) that visits isolated veterans and publishes free guides. It is not part of the '
            'U.S. Department of Veterans Affairs. Locations, phones and hours come from VA’s own facility data and are not '
            'telephone-confirmed. Report a change: <a href="mailto:travis@vethomeguard.org?subject=VA%20location%20correction">'
            f'travis@vethomeguard.org</a>.</p><p><a href="{up}">Veteran Resource Guide</a> · <a href="{up}{FOLDER}/">VA locations by state</a> · '
            f'<a href="{up}counties/">County veterans offices</a> · <a href="{up}privacy.html">Privacy</a></p></footer>\n'
            f'<script defer src="{up}assets/analytics.js"></script></body></html>\n')


NEAR_STYLE = ('.near{background:#fff;border:1px solid var(--line);border-top:4px solid var(--green);border-radius:9px;padding:20px 22px;margin:14px 0}'
              '.near h2{margin-top:0}.near form{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end}'
              '.near label{display:block;font-weight:650;margin-bottom:4px}'
              '.near input{font:inherit;font-size:20px;width:9ch;padding:8px 10px;border:2px solid #52665c;border-radius:6px}'
              '.near button{font:inherit;font-weight:650;padding:10px 16px;border-radius:6px;border:2px solid var(--green);cursor:pointer;'
              'background:var(--green);color:#fff}.near button.quiet{background:#fff;color:var(--green)}'
              '.near ol{padding-left:24px}.near li{margin:8px 0}.near .bad{color:#8f1d1d;font-weight:700}')


def state_zips(code, centroids, zip_states):
    """The ZIP code points in one state (same GeoNames file the bingo finders use), rounded to about a kilometer."""
    exceptions, zip3 = zip_states['exceptions'], zip_states['zip3']
    return {z: [round(p[0], 2), round(p[1], 2)] for z, p in sorted(centroids.items())
            if (exceptions.get(z) or zip3.get(z[:3])) == code}


def near_box(code, sname, zips):
    """Type a ZIP code (or use your location) and see the five closest locations on this page, closest first."""
    low = code.lower()
    return (f'<section class="near" aria-labelledby="near-h"><h2 id="near-h">Closest to you</h2>'
            f'<p>Type your ZIP code to see the five VA locations in {e(sname)} closest to you. Miles are as the crow flies.</p>'
            '<form id="near-form" action="#near-h"><div><label for="near-zip">Your ZIP code</label>'
            '<input id="near-zip" inputmode="numeric" autocomplete="postal-code" maxlength="5" pattern="[0-9]{5}" aria-describedby="near-status"></div>'
            '<button type="submit">Show closest</button><button type="button" class="quiet" id="near-locate" hidden>Use my location</button></form>'
            '<p id="near-status" role="status" aria-live="polite" class="meta">Your ZIP code and location stay on your device. We count only that a search was made.</p>'
            '<ol id="near-list" hidden></ol></section>'
            '<script>(function(){var Z=' + json.dumps(zips, separators=(',', ':')) + ',$=function(i){return document.getElementById(i)},'
            'places=[].slice.call(document.querySelectorAll("article.office[data-lat]")).map(function(a){'
            'return {id:a.id,name:a.querySelector("h3").textContent,lat:+a.dataset.lat,lon:+a.dataset.lon,'
            'kind:kindOf(a)}});'
            'function kindOf(a){for(var n=a.previousElementSibling;n;n=n.previousElementSibling)if(n.tagName==="H2")return n.textContent.replace(/ in .*$/,"");return ""}'
            'function miles(a,b,c,d){var r=Math.PI/180,x=Math.sin((c-a)*r/2),y=Math.sin((d-b)*r/2);'
            'return 7917.6*Math.asin(Math.sqrt(x*x+Math.cos(a*r)*Math.cos(c*r)*y*y))}'
            'function say(m,bad){var s=$("near-status");s.textContent=m;s.className=bad?"bad":"meta"}'
            'function count(p){if(typeof CustomEvent==="function"&&document.dispatchEvent)document.dispatchEvent(new CustomEvent("vhg:search",{detail:{path:"va-zip/' + low + '/"+p}}))}'
            'function show(lat,lon,where){var list=$("near-list"),top=places.map(function(p){return {p:p,m:miles(lat,lon,p.lat,p.lon)}})'
            '.sort(function(a,b){return a.m-b.m}).slice(0,5);list.innerHTML="";top.forEach(function(t){var li=document.createElement("li"),a=document.createElement("a");'
            'a.href="#"+t.p.id;a.textContent=t.p.name;li.appendChild(a);li.appendChild(document.createTextNode(" · "+(t.m<1?"under 1 mile":Math.round(t.m)+" miles")+(t.p.kind?" · "+t.p.kind:"")));list.appendChild(li)});'
            'list.hidden=!top.length;say("Closest to "+where+", nearest first. Tap a name for its phone, address and hours.")}'
            '$("near-form").addEventListener("submit",function(ev){ev.preventDefault();var z=$("near-zip").value.trim();'
            'if(!/^[0-9]{5}$/.test(z)){say("Please type the five numbers of your ZIP code.",true);count("bad");return}'
            'if(!Z[z]){$("near-list").hidden=true;say("ZIP code "+z+" is in another state. Open VA locations by state, at the bottom of this page.",true);count("other-state");return}'
            'show(Z[z][0],Z[z][1],"ZIP "+z);count("found")});'
            'if(navigator.geolocation){var b=$("near-locate");b.hidden=false;b.addEventListener("click",function(){say("Finding your location on your device...");'
            'navigator.geolocation.getCurrentPosition(function(pos){show(pos.coords.latitude,pos.coords.longitude,"your location");count("location")},'
            'function(){say("Your location is not available. Type your ZIP code instead.",true)},{maximumAge:600000,timeout:15000})})}'
            '}());</script>')


def summary(counts):
    return ', '.join(f'{counts[k]} {NOUN[k]}' for k, _, _ in SECTIONS if counts.get(k))


def outputs(root=ROOT):
    states = registry()
    centroids = json.loads((root / 'data/public/us-zip-centroids.json').read_text())
    zip_states = json.loads((root / 'data/public/zip-states.json').read_text())
    out, urls, rows, links = {}, [], [], {}
    for path in files():
        data = json.loads(path.read_text())
        code = data['state']
        state = states[code]
        sname, low = state['name'], code.lower()
        counts = {}
        for r in data['rows']:
            counts[r['kind']] = counts.get(r['kind'], 0) + 1
        src = data['source']
        body = [f'<p>{e(summary(counts))}. Grouped by kind, then by city. Facilities VA lists as closed are left out.</p>']
        # The same counts as a small chart; each row jumps to its section.
        body.append(count_bars([(SHORT[k], counts[k], '#' + k, KIND_ICON[k]) for k, _, _ in SECTIONS if counts.get(k)],
                               'kinds', f'VA locations in {sname}, by kind', 'Locations', '../../'))
        body.append(near_box(code, sname, state_zips(code, centroids, zip_states)))
        for kind, heading, blurb in SECTIONS:
            items = [r for r in data['rows'] if r['kind'] == kind]
            if items:
                body.append(f'<h2 id="{kind}">{e(heading)} in {e(sname)}</h2><p>{e(blurb)}</p>' + ''.join(card(r) for r in items))
        body.append('<h2>Not enrolled in VA health care?</h2><p>Call <a href="tel:+18772228387">877-222-8387</a> or apply '
                    f'with the help of a free veterans service officer: <a href="../../counties/{low}/">find your county’s '
                    'veterans office</a>.</p>')
        body.append(urgent(sname))
        body.append(f'<p class="meta">Source: U.S. Department of Veterans Affairs facility data (VA Facilities API), '
                    f'retrieved {when(src["retrieved_on"])}. Each location links to its own VA page where VA gives one. '
                    'Hours and services change; call before you go.</p>')
        body.append(f'<p><a class="button" href="../../{e(state["page"] if not state.get("base") else "")}">The full {e(sname)} veteran guide</a></p>')
        hero = (f'<small>Veteran Resource Guide · {e(sname)}</small><h1>VA locations in {e(sname)}</h1>'
                f'<p>Every VA medical center, clinic, Vet Center, benefits office and veterans cemetery in {e(sname)}, '
                'with phones, addresses and hours.</p>')
        rel = f'{FOLDER}/{low}/index.html'
        out[rel] = page(f'VA hospitals, clinics and Vet Centers in {sname}: find the closest | Veteran Resource Guide',
                        f'Type your ZIP code to find the closest VA medical center, clinic or Vet Center in {sname}. Every VA '
                        'location in the state, with phones, addresses and hours from VA’s facility data.',
                        rel, [('Veteran Resource Guide', '../../'), ('VA locations', '../'), (sname, None)], hero, ''.join(body), 2)
        urls.append(BASE_URL + f'{FOLDER}/{low}/')
        rows.append(f'<li><a href="{low}/">{e(sname)}</a> <span class="meta">({len(data["rows"])})</span></li>')
        links[code] = (f'<p id="va-locations-link"><a href="{FOLDER}/{low}/">Every VA location in {e(sname)}</a>'
                       f' · {e(summary(counts))}, with phones and hours.</p>')
    if rows:
        rel = f'{FOLDER}/index.html'
        hero = ('<small>Veteran Resource Guide</small><h1>VA locations by state</h1>'
                '<p>VA medical centers, clinics, Vet Centers, benefits offices and veterans cemeteries, one state at a time.</p>')
        out[rel] = page('VA medical centers, clinics and Vet Centers by state | Veteran Resource Guide',
                        'Find VA medical centers, clinics, Vet Centers, benefits offices and veterans cemeteries by state, '
                        'with phones, addresses and hours.',
                        rel, [('Veteran Resource Guide', '../'), ('VA locations', None)], hero,
                        f'<ul class="cols">{"".join(rows)}</ul>' + urgent(''), 1)
        urls.insert(0, BASE_URL + f'{FOLDER}/')
    return out, urls, links


if __name__ == '__main__':
    pages, urls, links = outputs()
    print(len(pages), 'pages,', len(urls), 'sitemap URLs,', len(links), 'state links')
