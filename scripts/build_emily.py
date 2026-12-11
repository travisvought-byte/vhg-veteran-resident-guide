"""Emily's Guide: help made for women veterans, nationally and in every state, D.C. and territory (December 11, 2026).

Travis, December 11, 2026: "there should be an Emily's guide or an Emily's map or an Emily's experience section to the
Vet Home Guard, which would be for women veterans, like Emily, who's on our board... the experience for female veterans
is often different than it is for male veterans, and they should have their own separate resource call-outs as well."
Named for Emily by first name only: no last name, photo or story.

  emily/index.html        the national page: the call center, Women Veteran Program Managers, health care, fertility
                          and family building, childcare during appointments, housing for women and mothers, the Center
                          for Women Veterans, jobs, legal help, women veteran groups by state, and the state chooser
  emily/<st>/index.html   one page per state, D.C. and territory: the state's own women veterans program, each VA
                          health system's women veteran care page, a map of VA medical centers, Vet Centers and
                          regional benefits offices on their real street addresses, and the women veteran groups the
                          IRS lists in the state

Canonical data (data/public/women-veterans/):
  va-women-care.json      VA's Women Veteran Program Manager locator, by state (hand-kept)
  state-programs.json     each state agency's own women veterans program, read on its own site
  groups.json             nonprofits whose IRS-registered name says they are for women veterans
                          (scripts/mining/women_veteran_groups.py, run by .github/workflows/women-veterans.yml)
plus the VA Facilities API rows the VA location pages use (data/public/va-facilities/).

Crisis lines sit near the end of every page, never as a banner at the top (Travis, November 28, 2026).
Run by scripts/build_public.py.
"""
import json
import re
from html import escape
from pathlib import Path

import place_map
import sister_routes
from build_county_pages import BASE_URL, STYLE, e, tel, urgent, when
from visuals import count_bars, icon, stylesheet

ROOT = Path(__file__).resolve().parents[1]
FOLDER = 'emily'
CHECKED = 'December 11, 2026'
DATA = ROOT / 'data/public/women-veterans'
CALL_CENTER = '<a href="tel:+18558296636">1-855-VA-WOMEN (855-829-6636)</a>'
EARTH_RULES = 'https://earthrules.org/help-groups/'

# Official pages each national fact comes from, read on CHECKED (the call center facts were read November 30, 2026
# for women-veterans.html and are the same page).
SOURCES = {
    'wvcc': ('VA Women Veterans Health Care: Women Veterans Call Center', 'https://www.womenshealth.va.gov/wvcc.asp'),
    'locator': ('VA Office of Women’s Health: Women Veteran Program Manager locator (updated September 12, 2025)',
                'https://womenshealth.va.gov/WOMENSHEALTH/wvpm-locator.asp'),
    'fertility': ('VA Women Veterans Health Care: Fertility services (updated April 14, 2026)',
                  'https://womenshealth.va.gov/WOMENSHEALTH/topics/fertility-services.asp'),
    'childcare': ('Federal Register, August 6, 2024: Veterans Child Care Assistance Program (38 U.S.C. 1709C)',
                  'https://www.govinfo.gov/content/pkg/FR-2024-08-06/html/2024-17353.htm'),
    'kids-care': ('VA Chillicothe Health Care: VA Kids Care (an example of an onsite child care center)',
                  'https://www.va.gov/chillicothe-health-care/programs/va-kids-care/'),
    'homeless': ('VA Homeless Programs: How does VA help homeless and at-risk women veterans? (updated April 30, 2026)',
                 'https://department.va.gov/homeless/how-does-va-help-homeless-and-at-risk-women-veterans/'),
    'cwv': ('VA Center for Women Veterans', 'https://department.va.gov/center-for-women-veterans/'),
    'cwv-contact': ('VA Center for Women Veterans: Contact us', 'https://department.va.gov/center-for-women-veterans/contacts/'),
    'dol': ('U.S. Department of Labor, Veterans’ Employment and Training Service: Women veterans',
            'https://www.dol.gov/agencies/vets/womenveterans'),
    'legal': ('VA Office of General Counsel: Legal services for veterans (updated July 18, 2023)',
              'https://www.va.gov/ogc/LegalServices.asp'),
    'mst-vha': ('VA Mental Health: VHA military sexual trauma coordinators',
                'https://www.mentalhealth.va.gov/MENTALHEALTH/msthome/vha-mst-coordinators.asp'),
    'mst-vba': ('VA Benefits: MST coordinators at VA regional offices', 'https://www.benefits.va.gov/benefits/mstcoordinators.asp'),
    'irs-bmf': ('IRS: Exempt Organizations Business Master File Extract',
                'https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf'),
    'irs-990n': ('IRS: Form 990-N (e-Postcard) bulk data',
                 'https://www.irs.gov/charities-non-profits/tax-exempt-organization-search-bulk-data-downloads'),
}

PHONE = re.compile(r'(?:1[-. ])?\(?\d{3}\)?[-. ]?\d{3}[-. ]\d{4}')
# The page itself shows 1-866-433-8387, but its call link dials 1-866-433-8487 (read December 11, 2026).
PHONE_NOTES = {'NM': 'The state’s page shows this number, but its own call button dials 866-433-8487. If one doesn’t answer, try the other.'}
SUBSECTION = {'03': 'Charity (501(c)(3))', '19': 'Veterans organization (501(c)(19))', '04': 'Social welfare group (501(c)(4))',
              '07': 'Social club (501(c)(7))', '08': 'Fraternal society (501(c)(8))', '10': 'Fraternal society (501(c)(10))',
              '23': 'Veterans association (501(c)(23))'}

EXTRA_STYLE = ('h3{color:var(--navy)}.cols{columns:3 13em;padding-left:20px}.cols li{break-inside:avoid;margin:4px 0}'
               '.start{background:#fff;border:1px solid var(--line);border-left:6px solid #7a3b69;border-radius:9px;padding:18px 22px;margin:16px 0}'
               '.start h2{margin-top:0}.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(15em,1fr));gap:12px;padding:0;list-style:none}'
               '.tiles li{background:#fff;border:1px solid var(--line);border-radius:9px;padding:14px 16px}'
               '.tiles a{font-weight:700;display:flex;gap:8px;align-items:center}.tiles .vi{width:24px;height:24px;flex:none;stroke:#7a3b69}'
               '.tiles span{display:block;font-size:15px;color:#52665c;margin-top:4px}'
               '.group{border-top:4px solid #7a3b69}.va{border-top:4px solid var(--navy)}'
               'h2 .vi{width:26px;height:26px;vertical-align:-4px;margin-right:6px;stroke:#7a3b69}'
               '.facts li{margin:6px 0}table.n{border-collapse:collapse;margin:10px 0;background:#fff}'
               'table.n th,table.n td{border:1px solid var(--line);padding:6px 10px;text-align:left}table.n td{text-align:right}')


def load(name):
    path = DATA / name
    return json.loads(path.read_text()) if path.exists() else None


def registry():
    return {s['code']: s for s in json.loads((ROOT / 'states/registry.json').read_text())}


def phones(text):
    """Every phone number in the text becomes a call link; the words around them stay."""
    out, last = [], 0
    for m in PHONE.finditer(text or ''):
        out.append(e(text[last:m.start()]) + tel(m.group(0)))
        last = m.end()
    return ''.join(out) + e((text or '')[last:])


def system_name(slug):
    words = slug.replace('-health-care', '').replace('-federal-va', '').split('-')
    name = ' '.join(w.upper() if w in ('dc',) else ('St.' if w == 'st' else w.capitalize()) for w in words)
    if slug.startswith('lovell'):
        return 'Captain James A. Lovell Federal Health Care Center'
    return f'VA {name} health care'


def h2(ident, text, ic=None, up=''):
    return f'<h2 id="{ident}">{icon(ic, up) if ic else ""}{e(text)}</h2>'


def src(*keys):
    return [SOURCES[k] for k in keys]


def sources_html(items, extra=''):
    lis = ''.join(f'<li><a href="{e(u)}" rel="noopener">{e(t)}</a></li>' for t, u in items)
    return (f'<h2 id="sources">Sources</h2><p class="small">Each fact on this page comes from one of these official pages or '
            f'datasets, read on or before {CHECKED}. {extra}Agencies change their programs, phones and hours; the linked page '
            'is the final word.</p><ul class="small">' + lis + '</ul>')


def page(title, description, path, crumbs, hero, body, depth, map_box=False):
    up = '../' * depth
    canonical = BASE_URL + path.replace('index.html', '')
    trail = ' › '.join(f'<a href="{e(href)}">{e(text)}</a>' if href else e(text) for text, href in crumbs)
    script = place_map.script(ROOT) if map_box else ''
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{e(title)}</title>\n<meta name="description" content="{e(description)}">\n'
            f'<link rel="canonical" href="{e(canonical)}">\n'
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">'
            f'<meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(canonical)}">'
            f'<meta property="og:image" content="{BASE_URL}assets/vhg-logo.png">\n'
            f'<link rel="icon" href="{up}favicon.ico"><style>{STYLE}{EXTRA_STYLE}</style>{stylesheet(up)}</head>\n'
            f'<body><header><nav aria-label="Breadcrumb" class="small">{trail}</nav>{hero}</header>\n'
            f'<main id="main">{body}</main>\n'
            '<footer><p>Emily’s Guide is named for Emily, a woman veteran on our board. It is free from '
            '<a href="https://www.vethomeguard.org/">Veteran Home Guardians</a>, an independent 501(c)(3) nonprofit '
            '(EIN 33-4637180). We are not the U.S. Department of Veterans Affairs. This page gives general information and '
            'referral routes; it does not decide eligibility or give legal advice. Nothing you read or click here is saved. '
            'Report a change: <a href="mailto:travis@vethomeguard.org?subject=Emily%27s%20Guide%20correction">'
            f'travis@vethomeguard.org</a>.</p><p><a href="{up}">Veteran Resource Guide</a> · <a href="{up}{FOLDER}/">Emily’s Guide</a> · '
            f'<a href="{up}women-veterans.html">Women veterans and VA</a> · <a href="{up}privacy.html">Privacy</a></p></footer>\n'
            f'{script}<script defer src="{up}assets/analytics.js"></script></body></html>\n')


# ------------------------------------------------------------------ the national page
def national_body(states, groups, care):
    up = '../'
    counts = (groups or {}).get('by_state', {})
    chooser = ''.join(f'<li><a href="{s.lower()}/">{e(states[s]["name"])}</a></li>'
                      for s in sorted(states, key=lambda c: states[c]['name']))
    top = sorted(((states[c]['name'], n, f'{c.lower()}/#groups', 'people') for c, n in counts.items() if c in states),
                 key=lambda r: (-r[1], r[0]))[:12]
    group_chart = (count_bars(top, 'groups-chart', 'Women veteran groups the IRS lists, the 12 states with the most',
                              'Groups', up) if top else '')
    group_total = (groups or {}).get('count')
    systems = sum(len(v) for v in care['states'].values())
    tiles = [
        ('#call', 'phone', 'Call a woman at VA', 'The Women Veterans Call Center'),
        ('#wvpm', 'user', 'Your Women Veteran Program Manager', f'At every VA health system ({systems} of them)'),
        ('#health', 'medical', 'Health care for women', 'Primary care, maternity care and MST care'),
        ('#fertility', 'heart', 'Fertility and family building', 'IVF rules, egg and embryo storage, adoption pay'),
        ('#childcare', 'people', 'Child care during appointments', 'VA’s child care program'),
        ('#housing', 'home', 'Housing for women and mothers', 'Programs that take your children too'),
        ('#jobs', 'clipboard', 'Jobs and careers', 'Department of Labor help for women veterans'),
        ('#legal', 'scale', 'Free legal help', 'Clinics in VA buildings and online answers'),
        ('#groups', 'people', 'Women veteran groups', 'Groups in your state, from the IRS list'),
        ('#states', 'pin', 'Your state', 'Your state’s program, VA sites on a map, groups'),
    ]
    tile_html = '<ul class="tiles">' + ''.join(
        f'<li><a href="{h}">{icon(ic, up)}{e(t)}</a><span>{e(s)}</span></li>' for h, ic, t, s in tiles) + '</ul>'
    return f'''
{tile_html}
<section class="start" aria-labelledby="call"><h2 id="call">{icon("phone", up)}Start with one call</h2>
<p>Call or text the <strong>Women Veterans Call Center</strong> at <strong>{CALL_CENTER}</strong>. Every person who answers is a woman, and some are veterans. It is free and private, and you don’t need to be enrolled in VA health care. A friend, relative or caregiver may call for you.</p>
<p><strong>Hours:</strong> Monday through Friday, 8:00 a.m. to 10:00 p.m. ET, and Saturday, 8:00 a.m. to 6:30 p.m. ET. After hours, they call you back the next day the center is open.</p>
<p>They help with enrolling or getting back into VA care, finding the women’s health staff near you, eligibility, prescriptions and appointments.</p></section>

{h2("states", "Pick your state", "pin", up)}
<p>Each state page lists the state’s own women veterans program, every VA health system’s women veteran care page, a map of VA medical centers, Vet Centers and benefits offices, and the women veteran groups registered there.</p>
<ul class="cols">{chooser}</ul>

{h2("wvpm", "Your Women Veteran Program Manager", "user", up)}
<p>Every VA health system has a <strong>Women Veteran Program Manager</strong>, whose job is to help women veterans get VA health care and benefits. VA lists {systems} of them by state in its <a href="{SOURCES["locator"][1]}" rel="noopener">Women Veteran Program Manager locator</a>, plus one for the VA clinic in Manila. Each one’s name and contact are on that health system’s “Women veteran care” page, which your state page links. VA also says every VA medical center and regional benefits office has an advocate for women veterans.</p>

{h2("health", "Health care made for women", "medical", up)}
<ul class="facts">
<li><strong>Primary care:</strong> Women’s Health Primary Care Providers give primary care, cervical and breast cancer screening, and referrals for specialty care.</li>
<li><strong>Pregnancy:</strong> every VA has a Maternity Care Coordinator, and VA covers your newborn on the day of birth and the 7 days after. The guide’s <a href="../women-veterans.html#maternity">women veterans page</a> lists what maternity care covers.</li>
<li><strong>After military sexual trauma:</strong> care for conditions related to MST is free, and you don’t need a disability rating or to have reported what happened. Every VA health care system has an MST coordinator (<a href="{SOURCES["mst-vha"][1]}" rel="noopener">VA’s list</a>), and every VA regional office has one for claims (<a href="{SOURCES["mst-vba"][1]}" rel="noopener">VA’s list</a>). See <a href="../mst.html">Help after military sexual trauma</a>.</li>
</ul>

{h2("fertility", "Fertility and building a family", "heart", up)}
<p>VA’s rules, from its fertility services page (updated April 14, 2026):</p>
<ul class="facts">
<li><strong>Any enrolled veteran</strong> can get a fertility evaluation and some treatments, whatever your service connection, relationship or marital status, or sexual orientation.</li>
<li><strong>IVF and other assisted reproduction</strong> need a service-connected condition that causes the infertility. Married, unmarried and single veterans can qualify. VA covers a partner only if the partner is your lawful spouse.</li>
<li><strong>Donor eggs, sperm or embryos</strong> may be used, but VA doesn’t pay to get them.</li>
<li><strong>Limits:</strong> up to 6 attempts to create embryos, for up to 3 completed embryo transfers in your lifetime. VA stores frozen embryos until the veteran’s death.</li>
<li><strong>Before cancer treatment or another medically needed treatment</strong> that could harm fertility, VA can freeze eggs or sperm and store them for up to 10 years. It doesn’t do this only to delay having children.</li>
<li><strong>Adoption:</strong> VA can repay up to $2,000 for each child under 18, up to $5,000 in a calendar year, for veterans who qualify. The form is VA Form 10-10152.</li>
</ul>
<p>To start, call the Women Veterans Call Center or ask your Women Veteran Program Manager.</p>

{h2("childcare", "Child care while you’re at VA", "people", up)}
<p>VA’s <strong>Veterans Child Care Assistance Program</strong> is permanent law (38 U.S.C. 1709C). It pays for child care during your VA health care appointment and the travel time to it: either at a free drop-in child care center inside some VA facilities, or as payment to a licensed child care provider near you. It isn’t at every VA, so ask your health system’s Women Veteran Program Manager or the call center what yours offers.</p>
<p>One example: Chillicothe VA’s <a href="{SOURCES["kids-care"][1]}" rel="noopener">VA Kids Care</a> takes children from 6 weeks to 12 years (to 18 with special needs), Monday through Friday, 7:30 a.m. to 5:00 p.m., for up to 3 hours, at no cost, after a one-time sign-up.</p>

{h2("housing", "Housing for women veterans and their children", "home", up)}
<p>Call VA’s <strong>National Call Center for Homeless Veterans</strong> at <a href="tel:+18774243838">877-424-3838</a>, any hour. VA says every VA medical center and regional benefits office has an advocate for women veterans who can help.</p>
<ul class="facts">
<li><strong>SSVF</strong> (Supportive Services for Veteran Families) and <strong>HUD-VASH</strong> (housing vouchers with VA case management) support the whole household, children included.</li>
<li><strong>Grant and Per Diem</strong> transitional housing and <strong>Health Care for Homeless Veterans</strong> contract residential care serve women with children who depend on them.</li>
<li>VA also runs <strong>Veterans Justice Outreach</strong> for veterans in the courts or jails, and <strong>Health Care for Reentry Veterans</strong> for those leaving prison.</li>
</ul>
<table class="n"><caption>Women veterans VA’s housing programs served, fiscal year 2025</caption>
<thead><tr><th scope="col">Program</th><th scope="col">Women served</th><th scope="col">Share of everyone served</th></tr></thead>
<tbody><tr><th scope="row">SSVF</th><td>14,264</td><td>16%</td></tr><tr><th scope="row">HUD-VASH</th><td>12,195</td><td>13%</td></tr>
<tr><th scope="row">Veterans Justice Outreach</th><td>3,504</td><td>8%</td></tr><tr><th scope="row">Grant and Per Diem</th><td>1,667</td><td>7%</td></tr>
<tr><th scope="row">Health Care for Homeless Veterans residential care</th><td>749</td><td>7%</td></tr><tr><th scope="row">Health Care for Reentry Veterans</th><td>398</td><td>4%</td></tr></tbody></table>
<p>The guide’s <a href="../homeless-veterans.html">homeless veterans page</a> explains each program. Our sister guide Yoga Mom Talk lists <a href="{sister_routes.YMT}help.html#housing">shelters and housing for women and families</a>.</p>

{h2("cwv", "VA’s Center for Women Veterans", "building", up)}
<p>The <a href="{SOURCES["cwv"][1]}" rel="noopener">Center for Women Veterans</a> watches over how VA serves women veterans and answers questions VA’s usual offices haven’t. Phone <a href="tel:+12024616193">202-461-6193</a>, email <a href="mailto:00W@va.gov">00W@va.gov</a>, or ask online at <a href="https://ask.va.gov/" rel="noopener">ask.va.gov</a> and pick Women Veteran as the topic. Mail: 810 Vermont Avenue NW, Washington, DC 20420.</p>

{h2("jobs", "Jobs and careers", "clipboard", up)}
<p>The Department of Labor says women are the fastest-growing group in both military service and the veteran community. Women veterans get the same employment help as men, and veterans get <strong>priority of service</strong> in every job training program the Department of Labor pays for. Start at an American Job Center (the guide’s state pages list them) or the <a href="{SOURCES["dol"][1]}" rel="noopener">Department of Labor’s women veterans page</a>, which links its research on women veterans and work.</p>

{h2("legal", "Free legal help", "scale", up)}
<p>VA lists <a href="{SOURCES["legal"][1]}" rel="noopener">free legal clinics inside VA facilities</a>, and the Veterans Justice Outreach specialist at your VA medical center can point you to legal help. VA also names three free online services: StatesideLegal.org, ABA Free Legal Answers and VetLex.org (VA doesn’t endorse them). For records, upgrades and claims, see the guide’s <a href="../va-claims-appeals.html">claims and appeals page</a> and <a href="../bad-paper/">discharge upgrade page</a>.</p>

{h2("groups", "Women veteran groups near you", "people", up)}
<p>{f"The IRS lists {group_total:,} nonprofits in good standing whose own registered name says they are for women veterans or servicewomen." if group_total else "The IRS list of women veteran groups is being read."} Each state page lists the ones there, with the city, the kind of group and a link to check it on the IRS site. We list a group because the IRS shows it registered, not because we’ve checked its work.</p>
{group_chart}

{h2("more", "More from our other free guides", "signpost", up)}
<ul class="facts">
<li><a href="{sister_routes.YMT}">Yoga Mom Talk</a>: help for mothers and families, by state.</li>
<li><a href="https://mobilitytalk.org/">Mobility Talk</a>: disability help and rights.</li>
<li><a href="https://earthrules.org/help-groups.html#veterans">Support groups for veterans and families</a> (Earth Rules).</li>
</ul>
'''


# ------------------------------------------------------------------ one state's page
def va_rows(code):
    path = ROOT / f'data/public/va-facilities/{code.lower()}.json'
    if not path.exists():
        return [], None
    data = json.loads(path.read_text())
    keep = []
    for r in data['rows']:
        cls = r.get('classification') or ''
        # Mobile Vet Centers are left out, as on the county pages: their listed address is where the van is kept.
        if (r['kind'] == 'health' and ('Medical Center' in cls or 'Health Care Center' in cls)) \
                or (r['kind'] == 'vet_center' and 'Mobile' not in r['name']) \
                or (r['kind'] == 'benefits' and 'Regional' in cls):
            keep.append(r)
    order = {'health': 0, 'benefits': 1, 'vet_center': 2}
    keep.sort(key=lambda r: (order[r['kind']], r.get('city') or '', r['name']))
    return keep, data['source']


def system_of(r):
    m = re.search(r'va\.gov/([a-z0-9-]+)/', r.get('website') or '')
    return m.group(1) if m and m.group(1).endswith(('health-care', '-va')) else ''


def va_card(r, care_urls):
    kind = {'health': 'facility', 'benefits': 'assisted', 'vet_center': 'center'}[r['kind']]
    sub = {'health': 'VA medical center' if 'Medical Center' in (r.get('classification') or '') else 'VA health care center',
           'benefits': 'VA regional benefits office', 'vet_center': 'Vet Center'}[r['kind']]
    at = (f' data-pm-lat="{r["lat"]:.6f}" data-pm-lon="{r["long"]:.6f}" data-pm-kind="{kind}" data-pm-sub="{e(sub + " · " + (r.get("city") or ""))}"'
          if r.get('lat') is not None and r.get('long') is not None else '')
    parts = [f'<article class="va" id="{e(r["id"])}"{at}><h3 style="margin:0 0 4px;font-size:20px">{e(r["name"])}</h3>',
             f'<p class="meta" style="margin:0">{e(sub)}</p>', f'<p class="phone">{tel(r["phone"])}</p>',
             f'<p>{e(r["address"])}, {e(r["city"])}, {e(r["state"])} {e(r["zip"])}</p>']
    if r.get('hours'):
        parts.append(f'<p><strong>Hours:</strong> {e(r["hours"])}</p>')
    links = []
    system = system_of(r)
    if r['kind'] == 'health' and system in care_urls:
        links.append(f'<a href="{e(care_urls[system])}" rel="noopener">Women veteran care here, and the Women Veteran Program Manager</a>')
    if r['kind'] == 'benefits':
        parts.append('<p>VA says every regional benefits office has an advocate for women veterans. Ask for them.</p>')
    if r['kind'] == 'vet_center':
        parts.append('<p>Counseling, including after military sexual trauma (see <a href="../../mst.html">Help after military sexual trauma</a>).</p>')
    if r.get('website'):
        links.append(f'<a href="{e(r["website"])}" rel="noopener">VA page for this location</a>')
    if links:
        parts.append('<p>' + ' · '.join(links) + '</p>')
    parts.append('</article>')
    return ''.join(parts)


def group_card(g):
    kind = SUBSECTION.get(g.get('subsection'), 'Tax-exempt group')
    since = f' · IRS-recognized since {g["ruling"][:4]}' if (g.get('ruling') or '')[:4].isdigit() and g['ruling'][:4] != '0000' else ''
    links = [f'<a href="{e(g["irs_check"])}" rel="noopener">Check it on the IRS site</a>']
    if g.get('website'):
        links.insert(0, f'<a href="{e(g["website"])}" rel="noopener nofollow">Website it gave the IRS</a>')
    return (f'<article class="group"><h3 style="margin:0 0 4px;font-size:19px">{e(g["name"])}</h3>'
            f'<p class="meta" style="margin:0">{e(g["city"])}, {e(g["state"])} {e(g["zip"])} · {e(kind)}{e(since)}</p>'
            f'<p>{" · ".join(links)}</p></article>')


def program_block(p, sname):
    url = p.get('url')
    agency = p.get('agency') or f'{sname} veterans agency'
    phone = p.get('phone') or ''
    email = p.get('email') or ''
    lines = []
    if p.get('has_women_program'):
        name = p.get('program') or 'Women veterans program'
        lines.append(f'<h3 style="margin-top:0">{e(name)}</h3><p class="meta">{e(agency)}</p>')
        if p.get('what'):
            lines.append(f'<p>{e(p["what"])}</p>')
    else:
        lines.append(f'<h3 style="margin-top:0">{e(agency)}</h3>')
        lines.append(f'<p>We didn’t find a separate women veterans program on its site on {CHECKED}. Its staff and the '
                     'county veterans service officers can still help with state benefits.</p>')
        if p.get('program'):
            lines.append(f'<p>What its site has for women veterans: {e(p["program"])}.</p>')
    if phone:
        lines.append(f'<p class="phone">{phones(phone)}</p>')
        if p['state'] in PHONE_NOTES:
            lines.append(f'<p class="small">{e(PHONE_NOTES[p["state"]])}</p>')
    if email:
        lines.append(f'<p>Email: <a href="mailto:{e(email)}">{e(email)}</a></p>')
    if url:
        label = 'The program’s page' if p.get('has_women_program') else 'The agency’s page'
        lines.append(f'<p><a href="{e(url)}" rel="noopener">{label}</a></p>')
    if not p.get('confirmed') and url:
        lines.append(f'<p class="small">Its page didn’t open for us on {CHECKED}, so check it before you rely on what it says.</p>')
    if not url and not phone:
        lines.append(f'<p>We couldn’t find a page for it on {CHECKED}. The guide’s <a href="../../counties/{p["state"].lower()}/">county veterans offices</a> can help.</p>')
    return '<article class="office">' + ''.join(lines) + '</article>'


def state_body(code, state, program, care, groups):
    sname, low = state['name'], code.lower()
    up = '../../'
    rows, va_src = va_rows(code)
    systems = care['states'].get(code, [])
    care_urls = {}
    for systems_ in care['states'].values():
        for s in systems_:
            care_urls[s['system']] = s['url']
    # Health systems with care sites in the state, from VA's own facility data, beside the ones the locator files here.
    here = list(dict.fromkeys([s['system'] for s in systems] + [system_of(r) for r in rows if r['kind'] == 'health' and system_of(r)]))
    mine = [g for g in (groups or {}).get('groups', []) if g['state'] == code]
    body = []
    body.append(f'''<section class="start" aria-labelledby="call"><h2 id="call">{icon("phone", up)}Start with one call</h2>
<p>The <strong>Women Veterans Call Center</strong>, {CALL_CENTER}, is free and private, and every person who answers is a woman. They can find the women’s health staff nearest you in {e(sname)}. Monday to Friday 8 a.m. to 10 p.m. ET, Saturday 8 a.m. to 6:30 p.m. ET.</p></section>''')
    body.append(h2('state-program', f'{sname}’s own help for women veterans', 'flag', up))
    body.append(program_block(program, sname) if program else
                f'<p>We have no state program on file. The guide’s <a href="../../counties/{low}/">county veterans offices</a> can help.</p>')
    body.append(h2('va-care', f'Women veteran care at VA in {sname}', 'medical', up))
    if here:
        items = ''.join(f'<li><a href="{e(care_urls[s])}" rel="noopener">{e(system_name(s))}: women veteran care</a></li>'
                        for s in here if s in care_urls)
        body.append('<p>Each page names the health system’s Women Veteran Program Manager and how to reach them, and lists its '
                    f'women’s health services.</p><ul class="facts">{items}</ul>')
    else:
        body.append('<p>VA’s locator lists no health system here. Call the Women Veterans Call Center to find the nearest one.</p>')
    if rows:
        box = place_map.box('va-list', up + 'assets/map/', title=f'VA medical centers, Vet Centers and benefits offices in {sname}',
                            label=f'Map of VA medical centers, Vet Centers and regional benefits offices in {sname}',
                            legend=[('facility', 'VA medical center or health care center'), ('center', 'Vet Center'), ('assisted', 'Regional benefits office')],
                            privacy_href=up + 'privacy.html', street=True)
        body.append(box)
        body.append(f'<div id="va-list">{"".join(va_card(r, care_urls) for r in rows)}</div>')
        body.append(f'<p class="small">Locations, phones and hours come from VA’s facility data, retrieved {when(va_src["retrieved_on"])}. '
                    f'Every clinic in the state is on the guide’s <a href="../../va-locations/{low}/">VA locations in {e(sname)}</a> page.</p>')
    body.append(h2('groups', f'Women veteran groups in {sname}', 'people', up))
    if groups is None:
        body.append('<p>The IRS list of women veteran groups is being read.</p>')
    elif mine:
        body.append(f'<p>{len(mine)} nonprofit{"s" if len(mine) != 1 else ""} in good standing whose IRS-registered name says '
                    'they are for women veterans or servicewomen, by city. We list a group because the IRS shows it registered, '
                    'not because we’ve checked its work. Street addresses are left out because they are often a member’s home.</p>'
                    + ''.join(group_card(g) for g in mine))
    else:
        body.append(f'<p>The IRS list shows no group in {e(sname)} whose registered name says it is for women veterans. '
                    'Many veterans posts and groups welcome women without saying so in their name; see the national groups on '
                    '<a href="../#groups">Emily’s Guide</a>, or ask your county veterans office.</p>')
    body.append(h2('national', 'Help that works the same in every state', 'signpost', up))
    body.append('<ul class="tiles">' + ''.join(
        f'<li><a href="../#{h}">{icon(ic, up)}{e(t)}</a></li>' for h, ic, t in [
            ('fertility', 'heart', 'Fertility, IVF and adoption'), ('childcare', 'people', 'Child care during VA appointments'),
            ('housing', 'home', 'Housing for women and mothers'), ('health', 'medical', 'Maternity and MST care'),
            ('jobs', 'clipboard', 'Jobs and careers'), ('legal', 'scale', 'Free legal help'),
            ('cwv', 'building', 'VA’s Center for Women Veterans')]) + '</ul>')
    more = []
    if not sister_routes.territory(sname):
        more.append(f'<li><a href="{sister_routes.ymt_state(code)}">Yoga Mom Talk in {e(sname)}</a>: help for mothers and families.</li>')
        more.append(f'<li><a href="{EARTH_RULES}{sister_routes.state_slug(sname)}.html">Support groups in {e(sname)}</a> (Earth Rules).</li>')
    more.append(f'<li><a href="{sister_routes.mobility_state(sname)}">Mobility Talk in {e(sname)}</a>: disability help and rights.</li>')
    guide = '' if state.get('base') else state['page']
    more.append(f'<li><a href="../../{e(guide)}">The full {e(sname)} veteran guide</a>, with county veterans offices and programs.</li>')
    body.append(h2('more', 'More help for you', 'arrow-right', up) + '<ul class="facts">' + ''.join(more) + '</ul>')
    body.append(urgent(sname))
    items = [SOURCES['wvcc'], SOURCES['locator'], SOURCES['homeless']]
    if program and program.get('url'):
        items.append((f'{program.get("agency") or sname}: {program.get("program") or "veterans agency"}', program['url']))
    if rows:
        items.append(('VA Facilities API (VA’s facility data)', 'https://developer.va.gov/explore/facilities'))
    if groups is not None:
        items += [SOURCES['irs-bmf'], SOURCES['irs-990n']]
    body.append(sources_html(items))
    return ''.join(body), bool(rows)


def outputs(root=ROOT):
    states = registry()
    care = load('va-women-care.json')
    programs = {p['state']: p for p in load('state-programs.json')['rows']}
    groups = load('groups.json')
    out, urls = {}, []
    hero = ('<small>Veteran Resource Guide · Emily’s Guide</small><h1>Emily’s Guide for women veterans</h1>'
            '<p>Women who served often need different help than men do. This guide gathers it in one place: women’s health '
            'care at VA, fertility and family building, child care, housing for women and mothers, jobs, legal help and '
            'women veteran groups, nationally and in every state.</p>'
            f'<p class="small">Named for Emily, a woman veteran on our board. Facts checked against official sources on {CHECKED}.</p>')
    rel = f'{FOLDER}/index.html'
    out[rel] = page('Emily’s Guide for women veterans: VA women’s health, fertility, child care, housing | Veteran Resource Guide',
                    'Free help for women veterans: the Women Veterans Call Center, Women Veteran Program Managers, IVF and '
                    'fertility rules, child care during VA visits, housing for women and mothers, jobs, legal help and '
                    'women veteran groups in every state.',
                    rel, [('Veteran Resource Guide', '../'), ('Emily’s Guide', None)], hero,
                    national_body(states, groups, care) + urgent('') + sources_html(
                        src('wvcc', 'locator', 'fertility', 'childcare', 'kids-care', 'homeless', 'cwv', 'cwv-contact', 'dol',
                            'legal', 'mst-vha', 'mst-vba', 'irs-bmf', 'irs-990n')), 1)
    urls.append(BASE_URL + f'{FOLDER}/')
    for code, state in states.items():
        sname, low = state['name'], code.lower()
        body, has_map = state_body(code, state, programs.get(code), care, groups)
        hero = (f'<small>Veteran Resource Guide · Emily’s Guide</small><h1>Women veterans in {e(sname)}</h1>'
                f'<p>{e(sname)}’s own help for women veterans, women’s care at every VA health system, VA sites on a map, '
                'and the women veteran groups registered here.</p>'
                f'<p class="small">Part of Emily’s Guide, named for Emily, a woman veteran on our board. Checked {CHECKED}.</p>')
        rel = f'{FOLDER}/{low}/index.html'
        out[rel] = page(f'Women veterans in {sname}: VA women’s care, state program and groups | Emily’s Guide',
                        f'Help for women veterans in {sname}: the state’s women veterans program, each VA health system’s '
                        'Women Veteran Program Manager, VA medical centers and Vet Centers on a map, and women veteran groups.',
                        rel, [('Veteran Resource Guide', '../../'), ('Emily’s Guide', '../'), (sname, None)], hero, body, 2,
                        map_box=has_map)
        urls.append(BASE_URL + f'{FOLDER}/{low}/')
    return out, urls


if __name__ == '__main__':
    pages, urls = outputs()
    print(len(pages), 'pages,', len(urls), 'sitemap URLs')
