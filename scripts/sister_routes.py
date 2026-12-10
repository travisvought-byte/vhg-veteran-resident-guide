"""Links inside the page body to the sister guide that fits who the reader is (November 30, 2026).

Owner direction, November 28, 2026: the guides link to each other by how visitors identify, and send people to
the matching state page on the sister site, not only its home page. The footer line (scripts/related_guides.py)
names every guide on every page; this module adds the in-body lines where a page's own subject calls for one:

- every state guide page of the 50 states and D.C. (December 10, 2026): the shared "More for <State> from our other
  free guides" list near the end of the main content (family_section, from scripts/family_states.py, the same file in
  every guide's repository), with the same state on Mobility Talk, Yoga Mom Talk, Nina's Map, Afromaps, Abuse of
  Office's family court guide, The Reefer, Find Bingo and Earth Rules' support group finder. It replaced the older
  one-line list. A territory guide keeps that line, Mobility Talk only (state_line). The support group finder's
  veterans section is linked from the crisis and urgent lines on every state page, territories included
  (scripts/unified_guide.py, SUPPORT_GROUPS_HUB).
- every veteran program page (scripts/build_opportunities.py, program_block):
  - a program about disability (disabled-veteran plates, adapted homes, adaptive sports, service dogs and so on):
    the state's Mobility Talk page, plus the Mobility Talk topic page when the program fits one
  - a program for tribal or Native veterans, or run through tribal veterans service officers: the state's Nina's Map page
  - a program run by a state cannabis regulator: the state's page on The Reefer
  - an Ohio veterans treatment court program: Abuse of Office's plain-language rights page (Ohio only)

Each sister site's state pages use the state's name as the slug (texas.html, district-of-columbia.html), except
Yoga Mom Talk, which uses the two-letter code (tx.html). tests/sister_routes.py checks the rules and the output.
"""
import re
from html import escape

MOBILITY = 'https://mobilitytalk.org/'
NINA = 'https://ninas-map.com/'
YMT = 'https://www.yogamomtalk.com/'
REEFER = 'https://the-reefer.com/'
AOO_RIGHTS = 'https://abuseofoffice.org/rights.html'
AOO_FAMILY = 'https://abuseofoffice.org/family-court-guide/'
# Earth Rules' support group finder: one page per state and D.C. (no territory pages), and its veterans section.
SUPPORT_GROUPS = 'https://earthrules.org/help-groups/'
SUPPORT_GROUPS_HUB = 'https://earthrules.org/help-groups.html#veterans'


def e(text):
    return escape(str(text or ''), quote=True)


def state_slug(name):
    """texas, district-of-columbia, new-york: the slug Mobility Talk, Nina's Map and The Reefer use for a state."""
    s = name.lower().replace('&', ' and ').replace('’', '').replace("'", '').replace('.', '')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


# The five U.S. territories (December 1, 2026): Mobility Talk has a page for each (its U.S. Virgin Islands slug keeps
# the "u-s"), and a Spanish page for Puerto Rico. Nina's Map and Yoga Mom Talk have no territory pages, so a territory
# guide links Mobility Talk only.
TERRITORY_SLUGS = {'PR': 'puerto-rico', 'GU': 'guam', 'VI': 'u-s-virgin-islands', 'MP': 'northern-mariana-islands',
                   'AS': 'american-samoa'}
TERRITORY_NAMES = {'Puerto Rico': 'PR', 'Guam': 'GU', 'U.S. Virgin Islands': 'VI', 'Northern Mariana Islands': 'MP',
                   'American Samoa': 'AS'}
MOBILITY_SPANISH = {'PR': f'{MOBILITY}discapacidad-puerto-rico.html'}


def territory(name):
    """The two-letter code when the name is a U.S. territory, else None."""
    return TERRITORY_NAMES.get(name)


def mobility_state(name):
    code = territory(name)
    return f'{MOBILITY}states/{TERRITORY_SLUGS[code] if code else state_slug(name)}.html'


def nina_state(name):
    return f'{NINA}states/{state_slug(name)}.html'


def ymt_state(code):
    return f'{YMT}states/{code.lower()}.html'


def aoo_family_state(name):
    """The state's page in Abuse of Office's family court guide (50 states and D.C.; no territory pages)."""
    return f'{AOO_FAMILY}{state_slug(name)}.html'


def reefer_state(name):
    return f'{REEFER}national/{state_slug(name)}.html'


def support_groups_state(name):
    """The state's page in Earth Rules' support group finder (50 states and D.C.; no territory pages)."""
    return f'{SUPPORT_GROUPS}{state_slug(name)}.html'


def state_line(code, name):
    """One line on a state guide page: the same state on the sister guides built for who the reader is."""
    n = e(name)
    if code in TERRITORY_SLUGS:
        spanish = (f' · <a href="{MOBILITY_SPANISH[code]}" hreflang="es" lang="es">ayuda por discapacidad en {n}</a> '
                   '(Mobility Talk, en español)') if code in MOBILITY_SPANISH else ''
        return (f'<p id="sister-guides-link"><strong>More free help in {n}</strong> from our sister guides: '
                f'<a href="{mobility_state(name)}">disability and mobility help in {n}</a> (Mobility Talk){spanish}.</p>')
    return (f'<p id="sister-guides-link"><strong>More free help in {n}</strong> from our sister guides: '
            f'<a href="{mobility_state(name)}">disability and mobility help in {n}</a> (Mobility Talk) · '
            f'<a href="{nina_state(name)}">Native American, Alaska Native and Indigenous help in {n}</a> (Nina\'s Map) · '
            f'<a href="{ymt_state(code)}">help for moms and families in {n}</a> (Yoga Mom Talk) · '
            f'<a href="{aoo_family_state(name)}">family court in {n}, from custody to appeals</a> (Abuse of Office) · '
            f'<a href="{support_groups_state(name)}">support groups in {n}: AA, NA, Al-Anon, NAMI, grief and more</a> (Earth Rules).</p>')


def family_section(code, name, leave_out=('vets',), cls='handoff'):
    """The shared "More for <State> from our other free guides" list (scripts/family_states.py) for a state page of
    the 50 states and D.C. The Veteran Resource Guide leaves itself out; Find Bingo passes leave_out=('bingo',)."""
    import family_states
    return family_states.state_section(code, name, state_slug(name), leave_out=leave_out, cls=cls,
                                       icon='<span aria-hidden="true">🧭</span> ')


# ------------------------------------------------------------------ which veteran programs get which line

def _text(r):
    """The words a reader sees about the program (not the editor's notes)."""
    return ' '.join(str(r.get(k) or '') for k in ('name', 'organization', 'summary', 'eligibility', 'how_to_apply', 'location'))


DISABILITY = re.compile(
    r'\b(disab\w*|adaptive|adapted|wheelchairs?|amput\w*|paralyz\w*|paraplegi\w*|quadripleg\w*|blind(ed|ness)?|deaf\w*|'
    r'hearing loss|spinal cord|prosthe\w*|service dogs?|handicap\w*|limited mobility|mobility (equipment|devices?|aids?|scooters?)|'
    r'accessibility (changes|modifications|renovations)|accessible (homes?|bathrooms?|vehicles?|smart homes?)|ada-accessible)\b', re.I)
NATIVE = re.compile(r'\b(tribal|tribes?|native americans?|alaska natives?|american indians?|indigenous|pueblos? of|'
                    r'nations, pueblos|native hawaiians?)\b', re.I)
CANNABIS = re.compile(r'\b(cannabis|marijuana)\b', re.I)
COURT = re.compile(r'\b(veterans? treatment courts?|treatment courts?|veterans courts?|justice-involved|jail|incarcerat\w*)\b', re.I)

# Mobility Talk topic pages, matched to what a program is about (first match wins).
MOBILITY_TOPICS = [
    (re.compile(r'\bservice dogs?\b', re.I), 'service-animals.html', 'service animals'),
    (re.compile(r'\b(parking|placards?|license plates?|plates?|tags?)\b', re.I), 'disability-parking.html', 'disability parking'),
    (re.compile(r'\b(home modifications?|adapted (homes?|housing)|adaptive housing|specially adapted (homes?|housing)|ramps?|grab bars?|'
                r'accessibility (changes|modifications|renovations)|accessible (homes?|bathrooms?|smart homes?))\b', re.I),
     'home-modifications.html', 'home modifications'),
    (re.compile(r'\b((adapted|adaptive|modified|accessible|wheelchair) (vehicles?|vans?|cars?|automobiles?|equipment for)|automobiles? or other conveyance|automobile allowance|'
                r'vehicle (adaptations?|modifications?)|adaptive driving)\b', re.I), 'accessible-vehicles.html', 'accessible vehicles and driving'),
    (re.compile(r'\b(jobs?|employment|hiring)\b', re.I), 'disability-jobs.html', 'jobs and keeping your benefits'),
]


def disability(r):
    return bool(DISABILITY.search(_text(r)))


def native(r):
    return bool(NATIVE.search(_text(r)))


def cannabis(r):
    return bool(CANNABIS.search(_text(r)))


def ohio_court(r, state):
    return bool(state and state['code'] == 'OH' and COURT.search(_text(r)))


def mobility_topic(r):
    t = ' '.join(str(r.get(k) or '') for k in ('name', 'summary'))
    return next(((page, words) for rx, page, words in MOBILITY_TOPICS if rx.search(t)), None)


def program_block(r, state):
    """The in-body lines for one program page, or '' when none fits. state is the registry entry, or None nationwide."""
    name = state['name'] if state else ''
    items = []
    if disability(r):
        if state:
            items.append(f'<li><a href="{mobility_state(name)}">Disability and mobility help in {e(name)}</a> '
                         '<span class="small">(Mobility Talk: equipment, home changes, rides and benefits)</span></li>')
        else:
            items.append(f'<li><a href="{MOBILITY}states/">Disability and mobility help in every state</a> '
                         '<span class="small">(Mobility Talk: equipment, home changes, rides and benefits)</span></li>')
        topic = mobility_topic(r)
        if topic:
            items.append(f'<li><a href="{MOBILITY}{topic[0]}">More on {e(topic[1])}</a> <span class="small">(Mobility Talk)</span></li>')
    if native(r):
        where = f'<a href="{nina_state(name)}">Native American, Alaska Native and Indigenous help in {e(name)}</a>' if state and not territory(name) else \
            f'<a href="{NINA}">Native American, Alaska Native and Indigenous help</a>'
        items.append(f'<li>{where} <span class="small">(Nina\'s Map: Native centers, health care, Nations and community)</span></li>')
    if cannabis(r) and state and not territory(name):
        items.append(f'<li><a href="{reefer_state(name)}">Cannabis laws and medical patient rules in {e(name)}</a> '
                     '<span class="small">(The Reefer)</span></li>')
    if ohio_court(r, state):
        items.append(f'<li><a href="{AOO_RIGHTS}">Your rights when arrested, jailed or in court in Ohio</a> '
                     '<span class="small">(Abuse of Office: plain language, with the law behind each right)</span></li>')
    if not items:
        return ''
    return f'<section id="sister-help" aria-labelledby="sister-help-title"><h2 id="sister-help-title">More free help for you</h2><ul>{"".join(items)}</ul></section>'
