#!/usr/bin/env python3
"""Five topic pages for every veteran (scripts/build_veteran_topics.py): VA travel pay, community care, women veterans,
LGBTQ+ veterans and homelessness. Each page carries the facts a veteran comes for as the official pages state them;
every source is an official https page (VA, DoD, HUD, eCFR), listed with the date read; every outside link is official
or a sister guide; the crisis lines sit low on the page, never as a banner at the top; every link inside the guide
resolves; each page is in the sitemap, on every state guide's "What help do you need?" list with its symbol, and
linked from the related pages. The homeless page links every state guide's housing list. The toxic exposure page has
its Gulf War illness, K2 and Red Hill section with VA sources read November 30, 2026.

Run: python3 tests/veteran_topics.py
"""
import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_veteran_topics as b  # noqa: E402


def official(url):
    host = urlsplit(url).netloc
    return urlsplit(url).scheme == 'https' and any(host == d or host.endswith('.' + d) for d in b.OFFICIAL)


def words_of(html):
    return unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)))


def links_resolve(html, slug):
    for href in set(re.findall(r'href="([^"]+)"', html)):
        href = unescape(href)
        if re.match(r'(https?:|mailto:|tel:|sms:)', href):
            continue
        target, _, anchor = href.partition('#')
        target = target.split('?')[0]
        if target in ('', './'):
            file = slug if target == '' else 'index.html'
        else:
            file = target + ('index.html' if target.endswith('/') else '')
        assert (ROOT / file).is_file(), f'{slug}: missing page {href}'
        if anchor:
            assert f'id="{anchor}"' in (ROOT / file).read_text(encoding='utf-8'), f'{slug}: missing anchor {href}'


# The facts each page is for, as the official pages state them (checked November 30, 2026).
FACTS = {
    'beneficiary-travel.html': ['41.5 cents ($0.415) per mile', '$3 one-way or $6 round-trip', 'up to $18 total each month',
                                'VA disability rating of 30% or higher', 'File your claim within 30 days of your appointment',
                                '30 calendar days after you complete the travel', 'Beneficiary Travel Self-Service System (BTSSS)',
                                'VA Form 10-3542', 'travel pay needs its own direct deposit', 'up to 50% of the local government employee rate',
                                'like an ambulance or wheelchair van', 'VA approved the travel in advance, unless it was an emergency',
                                'scheduled compensation and pension exam'],
    'community-care.html': ['June 6, 2019', 'VA MISSION Act', 'Veterans Choice Program', 'qualified under the 40-mile distance requirement as of June 6, 2018',
                            '30-minute average drive time', '20-day wait time', '60-minute average drive time', '28-day wait time',
                            'Ask your VA health care team for a referral', 'tell your VA team within 14 days', 'without a referral',
                            'in the past 24 months (2 years)', 'Family members can’t use it', '800-698-2411', '$30 in some cases',
                            'by law VA can’t pay claims for out-of-network providers'],
    'women-veterans.html': ['1-855-VA-WOMEN (855-829-6636)', 'Monday through Friday, 8:00 a.m. to 10:00 p.m. ET', 'Saturday, 8:00 a.m. to 6:30 p.m. ET',
                            'every representative is a woman', 'Women Veterans Program Managers (WVPMs)', 'every VA offers maternity care coordination',
                            'Maternity Care Coordinator', 'newborn care on the date of birth plus 7 days', 'at least two weeks before your due date',
                            'from 159,810 to more than 600,000', 'you don’t need to have reported what happened'],
    'lgbtq-veterans.html': ['Veteran Care Coordinator (VCC)', 'every VA facility has a local Veteran Care Coordinator',
                            'from February 28, 1994, to September 20, 2011', 'more than 13,000', 'nearly 2,000', 'more than 96 percent',
                            '84% of DADT veterans', 'Discharged less than 15 years ago', 'DD Form 293', 'DD Form 149',
                            'may result in additional benefits through VA', 'October 13, 2022', 'not retroactive',
                            'homosexual acts involving aggravating circumstances or other factors affecting the performance of duty'],
    'homeless-veterans.html': ['1-877-4AID-VET (877-424-3838)', 'open 24/7', 'Homeless Coordinator', 'HUD-VASH', 'Housing Choice Voucher',
                               'Supportive Services for Veteran Families', 'rapid re-housing', 'Grant and Per Diem (GPD)',
                               'Health Care for Homeless Veterans (HCHV)', 'Contract Residential Services', 'one- to three-day events',
                               'Veterans Justice Outreach'],
    'dental-care.html': ['inextricably linked to the clinical success of another Medicare-covered treatment', 'organ transplant',
                         'heart valve replacement', 'head and neck cancer', 'dialysis for end-stage renal disease (ESRD)',
                         'Pulling infected teeth (extractions)', 'Use a dentist who is enrolled in Medicare',
                         'Federal law sets no minimum for adults', 'must provide or obtain routine and 24-hour emergency dental care',
                         'refer the resident within 3 days', 'incurred medical expense', 'A temporary 100% rating doesn’t count',
                         'VA Dental Insurance Program (VADIP)', 'Delta Dental and MetLife', 'you pay the whole premium and the copayments'],
    'va-health-care.html': ['24 continuous months or the full period', 'didn’t receive a dishonorable discharge', 'VA Form 10-10EZ',
                            'Health Eligibility Center, PO Box 5207, Janesville, WI 53547-5207', '877-222-8387',
                            'Monday through Friday, 8:00 a.m. to 8:00 p.m. ET', '8 priority groups', 'less than 1 week',
                            'Veteran Health Identification Card (VHIC)', 'Character of Discharge review'],
    'diabetes.html': ['nearly 25 percent of VA’s patients', 'Diabetes Self-Management Education and Support (DSMES)', 'MOVE!',
                      'PAVE, Prevention of Amputation in Veterans Everywhere', 'at least once a year', 'eye care referral every year',
                      'TeleEye', '38 CFR 3.309(e)', 'at least 10% disabling', 'January 9, 1962, to May 7, 1975',
                      'September 1, 1967, to August 31, 1971', 'diagnostic code 7913', 'Manageable by restricted diet only',
                      'evaluate compensable complications of diabetes separately', 'once you’ve been charged $700',
                      'no more than $35', 'Program of General Caregiver Support Services', '1-855-260-3274',
                      'fast heartbeat, shaking, sweating', 'injectable glucagon is the best treatment', 'fruity-smelling breath',
                      'stays at 300 mg/dL or above'],
}
SECTIONS = {
    'beneficiary-travel.html': ['who', 'caregivers', 'what', 'deductible', 'file', 'special-mode', 'rides'],
    'community-care.html': ['what', 'eligible', 'standards', 'referral', 'urgent', 'travel'],
    'women-veterans.html': ['call-center', 'program-managers', 'maternity', 'mst', 'housing'],
    'lgbtq-veterans.html': ['care', 'dadt', 'apply', 'benefits', 'mst'],
    'homeless-veterans.html': ['call', 'programs', 'hud-vash', 'ssvf', 'hchv', 'stand-downs', 'your-state', 'more'],
    'va-health-care.html': ['who', 'discharge', 'apply', 'free-help', 'ready', 'priority', 'after'],
    'dental-care.html': ['medicare', 'medicare-when', 'medicare-what', 'medicare-how', 'medicare-advantage', 'medicaid', 'nursing-homes',
                         'va-dental', 'vadip', 'programs'],
    'diabetes.html': ['va-care', 'feet', 'eyes', 'agent-orange', 'where', 'file', 'rating', 'complications', 'medicines', 'va-copays',
                      'outside-va', 'caregivers', 'emergencies', 'low', 'dka', 'your-state', 'more'],
}
# Links the page must carry: the guide's own pages and the sister guides that fit the reader (PR #275's routing).
MUST_LINK = {
    'beneficiary-travel.html': ['community-care.html', b.MOBILITY_TRAVEL, b.MOBILITY_LOCAL],
    'community-care.html': ['beneficiary-travel.html', b.MOBILITY_LOCAL],
    'women-veterans.html': ['mst.html', 'homeless-veterans.html', b.YMT_PREGNANCY, b.YMT_HOUSING, b.YMT_STATES],
    'lgbtq-veterans.html': ['bad-paper/boards.html', 'bad-paper/free-help.html', 'bad-paper/va-without-upgrade.html', 'va-claims-appeals.html', 'mst.html'],
    'homeless-veterans.html': ['women-veterans.html#housing', 'justice.html', b.YMT_HOUSING, b.MOBILITY_HOUSING],
    'va-health-care.html': ['toxic-exposure.html', 'bad-paper/va-without-upgrade.html', 'counties/', 'community-care.html',
                            'beneficiary-travel.html', 'va-claims-appeals.html', b.MOBILITY_LOCAL],
    'dental-care.html': ['counties/', 'elder-abuse.html', 'opportunities/oh/franklin-county-vsc-dental.html', b.MOBILITY_DENTAL],
    'diabetes.html': ['va-health-care.html', 'toxic-exposure.html#agent-orange', 'va-claims-appeals.html#step-itf',
                      'va-claims-appeals.html#supplemental', 'survivors.html', 'counties/oh/', 'va-locations/oh/', b.EPHRAIMS_HELP,
                      b.EPHRAIMS_LAW, b.MOBILITY, b.MOBILITY_VISION, b.MOBILITY_EQUIPMENT, b.MOBILITY_RESPITE, b.YMT_DIABETES, b.EARTH_RULES_DIABETES, b.MOBILITY_DIABETES,
                      b.NINAS_MAP, b.AFROMAPS],
}

registry = json.loads((ROOT / 'states/registry.json').read_text())
sitemap = (ROOT / 'sitemap.xml').read_text()
css = (ROOT / 'assets/unified.css').read_text()
assert set(FACTS) == set(b.PAGES), 'every page is tested'

for slug, p in b.PAGES.items():
    html = (ROOT / slug).read_text(encoding='utf-8')
    main = html[html.index('<main'):html.index('</main>')]
    words = words_of(main)

    # One page, findable: its own title, description, canonical address and one heading, headings in order.
    assert html.count('<h1>') == 1, slug + ': one heading'
    assert f'<link rel="canonical" href="https://guide.vethomeguard.org/{slug}">' in html, slug + ': canonical'
    desc = re.search(r'<meta name="description" content="([^"]*)"', html)[1]
    assert 50 <= len(unescape(desc)) <= 170, f'{slug}: description length {len(unescape(desc))}'
    levels = [int(h) for h in re.findall(r'<h([1-6])\b', html)]
    assert all(b2 - a2 <= 1 for a2, b2 in zip(levels, levels[1:])), slug + ': no skipped heading levels'
    assert 'assets/analytics.js' in html, slug + ': counts visits'
    assert 'Report a problem with this page' in html, slug + ': report path'
    assert '<html lang="en">' in html, slug + ': language'

    for fact in FACTS[slug]:
        assert fact in words, f'{slug}: the page says {fact!r}'
    for section in SECTIONS[slug] + ['related', 'sources']:
        assert f'id="{section}"' in main, f'{slug}: section {section}'
    # A symbol on each section heading, hidden from screen readers (scripts/page_visuals.py), and one figure with a caption.
    for h2 in re.findall(r'<h2 id="(?!related|sources|urgent-lines)[^"]*">(.*?)</h2>', main):
        assert h2.startswith('<svg class="vi"') and 'aria-hidden="true"' in h2, f'{slug}: heading symbol on {words_of(h2)!r}'
    assert re.search(r'<figure class="vz[^"]*" aria-labelledby="[^"]+"><figcaption id=', main), slug + ': one captioned figure'
    assert all(re.search(r'\balt="[^"]+"', img) for img in re.findall(r'<img\b[^>]*>', html)), slug + ': images have alt text'

    # Every source is an official https page, listed under Sources with the date it was read.
    srcs = main[main.index('id="sources"'):]
    checked = p.get('checked', b.CHECKED)
    assert checked in srcs, slug + ': sources give the date read'
    assert f'Facts checked against official sources on {checked}' in html, slug + ': checked date in the header'
    for label, url in p['sources']:
        assert official(url) or url in b.MAKER, f'{slug}: unofficial source {url}'
        assert f'href="{url}"' in srcs.replace('&amp;', '&'), f'{slug}: cites {url}'
    # Every outside link in the body is official or a sister guide's page.
    for url in re.findall(r'href="(https?://[^"]+)"', main):
        url = unescape(url)
        assert official(url) or url in b.SISTER or url in b.MAKER, f'{slug}: outside link {url}'
    for href in MUST_LINK[slug]:
        assert f'href="{href}"' in main, f'{slug}: links to {href}'

    # No crisis or help banner at the top; where the page carries the crisis lines they sit low, with its resources.
    assert 'id="urgent-help"' not in html, slug + ': no crisis banner'
    assert not re.search(r'<(section|div)[^>]*class="[^"]*\b(notice|alert|banner)\b', html[:html.index('<main')]), slug + ': no banner in the header'
    if p['urgent']:
        assert 'id="urgent-lines"' in main and 'tel:988' in main and main.index('id="urgent-lines"') > len(main) // 2, slug + ': crisis lines low'

    links_resolve(html, slug)

    # Listed: the sitemap, every state guide's needs list with its symbol, and the related lists of the other new pages.
    assert f'<loc>https://guide.vethomeguard.org/{slug}</loc>' in sitemap, slug + ': in the sitemap'
    for s in registry:
        page = 'index.html' if s.get('base') else s['page']
        assert f'<a class="bingo-card" href="{slug}">' in (ROOT / page).read_text(encoding='utf-8'), f'{page} lists {slug}'
    assert f'.quick-links .bingo-card[href="{slug}"] strong::before{{--icon:' in css, slug + ': card symbol'
    for other in b.PAGES:
        if other != slug:
            assert f'href="{slug}"' in (ROOT / other).read_text(encoding='utf-8'), f'{other} links to {slug}'

# Specific numbers left out because no official page confirmed them: the BTSSS help line's phone number (VA's travel
# pay page names the call center without a number) and a count of free urgent care visits.
travel = words_of((ROOT / 'beneficiary-travel.html').read_text())
assert not re.search(r'BTSSS[^.]*\d{3}-\d{3}-\d{4}', travel), 'no unconfirmed BTSSS phone number'
assert not re.search(r'first (three|3) (urgent care )?visits', words_of((ROOT / 'community-care.html').read_text())), 'no unconfirmed free-visit count'

# The homeless page links every state guide's housing list.
homeless = (ROOT / 'homeless-veterans.html').read_text()
for s in registry:
    page = './' if s.get('base') else s['page']
    assert f'href="{page}?view=housing#directory"' in homeless, 'homeless page links the housing list for ' + s['name']
    text = (ROOT / ('index.html' if s.get('base') else s['page'])).read_text(encoding='utf-8')
    assert 'data-route="housing"' in text and 'id="directory"' in text, s['name'] + ' keeps its housing view and directory'

# Related pages link in.
for page, href in [('mst.html', 'women-veterans.html'), ('mst.html', 'lgbtq-veterans.html'),
                   ('bad-paper/index.html', '../lgbtq-veterans.html#dadt'), ('va-claims-appeals.html', 'beneficiary-travel.html'),
                   ('va-claims-appeals.html', 'lgbtq-veterans.html')]:
    assert f'href="{href}"' in (ROOT / page).read_text(encoding='utf-8'), page + ' links to ' + href

# Diabetes: no insulin or medicine dose numbers, and no VA insulin cap (VA's copay page, read December 21, 2026, names
# none); every state guide's county offices are linked; the related pages link in.
dia = words_of((ROOT / 'diabetes.html').read_text(encoding='utf-8'))
assert not re.search(r'\d+\s*(units?|mg\b|mcg|milligrams?)(?! ?/ ?dL)', dia), 'no medicine dose numbers'
assert not re.search(r'\bVA\b[^.]{0,60}insulin (copays?|cap)[^.]{0,40}\$35', dia), 'no unconfirmed VA insulin cap'
dhtml = (ROOT / 'diabetes.html').read_text(encoding='utf-8')
for s in registry:
    assert f'href="counties/{s["code"].lower()}/"' in dhtml, 'diabetes page links county offices for ' + s['name']
for page in ['toxic-exposure.html', 'va-claims-appeals.html']:
    assert 'href="diabetes.html"' in (ROOT / page).read_text(encoding='utf-8'), page + ' links to diabetes.html'

# Diabetes in Spanish (es/diabetes.html): the whole topic, paired with the English page by hreflang both ways, every
# section, date and phone the English page has, the 7913 criteria in the regulation's English words beside a translation
# labeled as ours, official Spanish sources where VA, CDC and Medicare publish them and English pages marked, no doses,
# the emergencies inside the page, every in-guide link resolving, the sitemap, the language links and the Spanish routing.
ES = b.ES_DIABETES
es_html = (ROOT / ES).read_text(encoding='utf-8')
es_main = es_html[es_html.index('<main'):es_html.index('</main>')]
es_words = words_of(es_main)
assert '<html lang="es">' in es_html and es_html.count('<h1>') == 1, ES + ': Spanish, one heading'
assert f'<link rel="canonical" href="{b.BASE_URL}{ES}">' in es_html, ES + ': canonical'
for html_, name in ((es_html, ES), (dhtml, 'diabetes.html')):
    for lang, url in (('en', b.BASE_URL + 'diabetes.html'), ('es', b.BASE_URL + ES), ('x-default', b.BASE_URL + 'diabetes.html')):
        assert f'<link rel="alternate" hreflang="{lang}" href="{url}">' in html_, f'{name}: hreflang {lang}'
assert '<a href="es/diabetes.html" hreflang="es" lang="es">Español</a>' in dhtml, 'diabetes.html: language link'
assert '<a href="../diabetes.html" hreflang="en" lang="en">English</a>' in es_html, ES + ': language link'
assert 'href="diabetes.html"' in (ROOT / 'es/index.html').read_text(encoding='utf-8'), 'es/index.html links the Spanish diabetes page'
assert f'<loc>{b.BASE_URL}{ES}</loc>' in sitemap, ES + ': in the sitemap'
assert 'assets/analytics.js' in es_html and 'Informe un problema con esta página' in es_html, ES + ': counter and report path'
levels = [int(h) for h in re.findall(r'<h([1-6])\b', es_html)]
assert all(b2 - a2 <= 1 for a2, b2 in zip(levels, levels[1:])), ES + ': no skipped heading levels'
for section in SECTIONS['diabetes.html'] + ['related', 'sources']:
    assert f'id="{section}"' in es_main, f'{ES}: section {section}'
for h2 in re.findall(r'<h2 id="(?!related|sources)[^"]*">(.*?)</h2>', es_main):
    assert h2.startswith('<svg class="vi"') and 'aria-hidden="true"' in h2, f'{ES}: heading symbol on {words_of(h2)!r}'
assert re.search(r'<figure class="vz[^"]*" aria-labelledby="[^"]+"><figcaption id=', es_main), ES + ': one captioned figure'
for fact in ['casi el 25 por ciento de los pacientes del VA', 'PAVE, Prevention of Amputation in Veterans Everywhere',
             'por lo menos una vez al año', 'remisión al cuidado de la vista cada año', 'TeleEye', '38 CFR 3.309(e)',
             'por lo menos un 10%', 'del 9 de enero de 1962 al 7 de mayo de 1975', 'del 1 de septiembre de 1967 al 31 de agosto de 1971',
             'del 9 de enero de 1962 al 30 de junio de 1976', 'del 1 de diciembre de 1965 al 30 de septiembre de 1969',
             'del 16 de abril al 30 de abril de 1969', 'del 9 de enero de 1962 al 31 de julio de 1980',
             'del 1 de enero de 1972 al 30 de septiembre de 1977', 'código de diagnóstico 7913', 'traducción nuestra',
             'evalúe por separado las complicaciones compensables de la diabetes', '$700', 'no más de $35',
             'Programa de Servicios Generales de Apoyo al Cuidador', '1-855-260-3274', '800-698-2411',
             'latidos rápidos del corazón, temblores, sudoración', 'el glucagón inyectable es la mejor forma de tratarlo',
             'aliento con olor a fruta', 'se mantiene en 300 mg/dL o más']:
    assert fact.lower() in es_words.lower(), f'{ES}: the page says {fact!r}'
# The regulation's own English words for every rating, each beside its translation, and the translation labeled.
for rating, en, es in b.RATING_7913:
    assert f'<tr><td>{rating}</td><td lang="en">{en}</td><td>{es}</td></tr>' in es_main, f'{ES}: rating {rating}'
    assert f'<tr><td>{rating}</td><td>{en}</td></tr>' in dhtml, f'diabetes.html: rating {rating} in the regulation\'s words'
assert 'Traducción al español (nuestra, no oficial)' in es_main, ES + ': translation labeled'
# Sources: every one official (or a drugmaker's own page), dated; Spanish pages for VA, CDC and Medicare where they
# exist; every English page marked "(en inglés)" and hreflang="en".
srcs = es_main[es_main.index('id="sources"'):]
assert b.CHECKED_DIABETES_ES in srcs, ES + ': sources give the date read'
langs = {lang for _, _, lang in b.DIABETES_ES_SOURCES}
assert langs == {'es', 'en'}
for label, url, lang in b.DIABETES_ES_SOURCES:
    assert official(url) or url in b.MAKER, f'{ES}: unofficial source {url}'
    m = re.search(r'<a href="' + re.escape(url.replace('&', '&amp;')) + r'"([^>]*)>.*?</a>( \(en inglés\))?', srcs)
    assert m, f'{ES}: cites {url}'
    assert (lang == 'en') == bool(m[2]) == ('hreflang="en"' in m[1]), f'{ES}: {url} marked wrong'
for url in ['https://www.cdc.gov/diabetes/es/about/acerca-de-los-niveles-bajos-de-azucar-en-la-sangre-hipoglucemia.html',
            'https://www.cdc.gov/diabetes/es/about/acerca-de-la-cetoacidosis-diabetica.html', 'https://es.medicare.gov/coverage/insulin',
            'https://www.va.gov/resources/the-pact-act-and-your-va-benefits-esp/']:
    assert any(u == url and lang == 'es' for _, u, lang in b.DIABETES_ES_SOURCES), f'{ES}: Spanish source {url}'
for url in re.findall(r'href="(https?://[^"]+)"', es_main):
    url = unescape(url)
    assert official(url) or url in b.SISTER or url in b.MAKER, f'{ES}: outside link {url}'
for m in re.finditer(r'<a href="([^"]+)" hreflang="en"[^>]*>.*?</a>(.{0,13})', es_main):
    if m[1].startswith('http'):
        assert m[2].startswith(' (en inglés)'), f'{ES}: {m[1]} not marked (en inglés)'
# Routing: Yoga Mom Talk's Spanish diabetes page, and the English sister pages marked as English.
for url in [b.YMT_DIABETES_ES, b.MOBILITY_DIABETES_ES, b.EARTH_RULES_DIABETES, b.EPHRAIMS_HELP, b.EPHRAIMS_LAW, b.NINAS_MAP, b.AFROMAPS]:
    assert f'href="{url}"' in es_main, f'{ES}: links {url}'
# No doses, no unconfirmed VA insulin cap, no top banner; the emergencies sit inside the page.
assert not re.search(r'\d+\s*(units?|unidades|mg\b|mcg|miligramos?)(?! ?/ ?dL)', es_words), ES + ': no medicine dose numbers'
assert 'id="urgent-help"' not in es_html and not re.search(r'<(section|div)[^>]*class="[^"]*\b(notice|alert|banner)\b',
                                                          es_html[:es_html.index('<main')]), ES + ': no banner'
assert es_main.index('id="emergencies"') > len(es_main) // 2, ES + ': emergencies low on the page'
# Every state's county offices, and every in-guide link resolves (relative to es/).
for s in registry:
    assert f'href="../counties/{s["code"].lower()}/"' in es_main, f'{ES}: county offices for {s["name"]}'
for href in set(re.findall(r'href="([^"]+)"', es_html)):
    href = unescape(href)
    if re.match(r'(https?:|mailto:|tel:|sms:)', href):
        continue
    target, _, anchor = href.partition('#')
    target = target.split('?')[0]
    file = ES if target == '' else str((Path('es') / target).as_posix())
    parts = []
    for part in file.split('/'):
        if part == '..':
            parts.pop()
        elif part not in ('', '.'):
            parts.append(part)
    file = '/'.join(parts)
    if target.endswith('/') or target in ('./', ''):
        file = (file + '/index.html') if target else ES
    if target == './':
        file = 'es/index.html'
    assert (ROOT / file).is_file(), f'{ES}: missing page {href}'
    if anchor:
        assert f'id="{anchor}"' in (ROOT / file).read_text(encoding='utf-8'), f'{ES}: missing anchor {href}'

# Toxic exposure: the Gulf War illness, K2 and Red Hill section, with VA sources read November 30, 2026.
toxic = (ROOT / 'toxic-exposure.html').read_text(encoding='utf-8')
tmain = toxic[toxic.index('<main'):toxic.index('</main>')]
section = tmain[tmain.index('id="gulf-k2-red-hill"'):tmain.index('id="screening"')]
twords = words_of(section)
for fact in ['on or after August 2, 1990', 'at least 6 months', 'chronic multisymptom illness', 'from 2001 to 2005',
             'fully covered under the PACT Act', 'Airborne Hazards and Open Burn Pit Registry', 'about 16,000 known K2 veterans',
             'In November 2021', 'Red Hill Bulk Fuel Storage Facility', 'About 93,000 people', 'case by case',
             'read November 30, 2026']:
    assert fact in twords, 'toxic exposure section says ' + fact
for url in re.findall(r'href="(https?://[^"]+)"', section):
    assert official(unescape(url)), 'toxic section source ' + url
    assert f'href="{url}"' in tmain[tmain.index('id="sources"'):], 'toxic section source listed: ' + url
for anchor in ['gulf-k2-red-hill', 'gulf-war-illness', 'k2', 'red-hill']:
    assert toxic.count(f'id="{anchor}"') == 1, 'toxic anchor ' + anchor
assert 'href="#gulf-k2-red-hill"' in toxic, 'toxic table of contents lists the new section'

print(f'PASS veteran topics: {len(b.PAGES)} pages, {sum(len(p["sources"]) for p in b.PAGES.values())} official sources, '
      f'listed on {len(registry)} state guides and in the sitemap; homeless page links {len(registry)} state housing lists; '
      'toxic exposure has its Gulf War, K2 and Red Hill section; diabetes is in Spanish too.')
