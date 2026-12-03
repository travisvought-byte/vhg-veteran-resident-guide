"""Draft harvest files from official veterans-office pages, with Claude listing the offices.

    python3 scripts/mining/harvest_with_claude.py ID            # one state: find and read its pages, write the harvest
    python3 scripts/mining/harvest_with_claude.py ID --dry-run  # size the configured pages only: no Claude call, no cost
    python3 scripts/mining/harvest_with_claude.py MI:legal_aid  # one state's programs of one topic
    python3 scripts/mining/harvest_with_claude.py               # every entry in "queue" and "topic_queue" not yet run

Settings are in data/mining/claude-harvest.json; every run is added to data/mining/claude-harvest-spend.json. Each
state bills to the first key in data/mining/claude-accounts.json whose spend plus "state_reserve_usd" stays under its
budget and whose credit has not ended (claude_accounts.py); the job stops when no key has room.

For a state marked "discover", Claude's web search names, for each county that still shows only the statewide line,
the county government page that gives its veterans service officer. Those are leads: only addresses on a government
host (.gov, .us, .mil) are kept, and the script reads each page itself. Configured "pages" are read the same way. A page
that fails to load, refuses the request or shows a bot check is skipped and noted, never worked around.

The text of the pages that loaded goes to Claude in a few Messages API calls on that key; a call is
refused when the most it could cost is over "max_cost_usd". The script then checks every phone, address and hours value
Claude returns against the page text: a value it cannot find is left out, fax and cell lines are dropped, and a row
with no phone, or whose county the page does not name, is `uncertain`. Claude is told to leave out personal names, and
the script drops any email. The harvest is a draft for a person; candidates.py and the review decide what is published.

Entries in "topic_queue" (such as "MI:legal_aid") do the same for one kind of statewide record set out in "topics":
long-term care ombudsman programs, Centers for Independent Living or civil legal aid, with the counties each serves.
A state that already publishes that kind of record is passed over at no cost. Besides government hosts, a topic can
read the hosts it names (the ILRU directory, the ombudsman resource center) and, where "own_sites" is set, a program's
own website; a row from a program's own site is uncertain unless the page is that program's own and names it.
"""
import argparse
import datetime
import html.parser
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

import claude_accounts as accounts
import common as c

CONFIG = c.MINING / 'claude-harvest.json'
LEDGER = c.MINING / 'claude-harvest-spend.json'
SOURCE_ID = 'state-veterans-agency-county-directories'
REVIEW_METHOD = 'full_official_page_text'
USER_AGENT = 'VeteranResourceGuide-mining/1.0 (+https://guide.vethomeguard.org)'
BOT_CHECK = ('captcha', 'cf-chl', 'are you a robot', 'verify you are human', 'checking your browser')
REFUSAL = ('access denied', 'attention required', 'request unsuccessful', 'request blocked', 'just a moment...',
           'enable javascript and cookies')
FOOTER_MARK = '\n\nFooter of the page:\n'
SKIP_TAGS = {'script', 'style', 'noscript', 'svg', 'nav', 'footer', 'form', 'button', 'select', 'template', 'iframe'}
BREAK_TAGS = {'p', 'div', 'br', 'li', 'tr', 'td', 'th', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'section', 'article',
              'address', 'dd', 'dt', 'table', 'ul', 'ol', 'hr'}
EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')
NULLABLE = {'anyOf': [{'type': 'string'}, {'type': 'null'}]}
SCHEMA = {
    'type': 'object',
    'properties': {'offices': {'type': 'array', 'items': {
        'type': 'object',
        'properties': {
            'page': {'type': 'integer'},
            'office_name': {'type': 'string'},
            'scope': {'type': 'string', 'enum': ['county', 'city', 'regional', 'statewide']},
            'city': NULLABLE,
            'county': NULLABLE,
            'county_printed': {'type': 'boolean'},
            'phone': NULLABLE,
            'other_phones': {'type': 'array', 'items': {'type': 'string'}},
            'address': NULLABLE,
            'hours': NULLABLE,
            'serves': NULLABLE,
            'note': NULLABLE,
        },
        'required': ['page', 'office_name', 'scope', 'city', 'county', 'county_printed', 'phone', 'other_phones',
                     'address', 'hours', 'serves', 'note'],
        'additionalProperties': False,
    }}},
    'required': ['offices'],
    'additionalProperties': False,
}


TOPIC_SCHEMA = {
    'type': 'object',
    'properties': {'programs': {'type': 'array', 'items': {
        'type': 'object',
        'properties': {
            'page': {'type': 'integer'},
            'name': {'type': 'string'},
            'organization': NULLABLE,
            'own_site': {'type': 'boolean'},
            'phone': NULLABLE,
            'other_phones': {'type': 'array', 'items': {'type': 'string'}},
            'address': NULLABLE,
            'hours': NULLABLE,
            'statewide': {'type': 'boolean'},
            'counties': {'type': 'array', 'items': {'type': 'string'}},
            'area_printed': NULLABLE,
            'note': NULLABLE,
        },
        'required': ['page', 'name', 'organization', 'own_site', 'phone', 'other_phones', 'address', 'hours',
                     'statewide', 'counties', 'area_printed', 'note'],
        'additionalProperties': False,
    }}},
    'required': ['programs'],
    'additionalProperties': False,
}
# Hosts that are never a program's own site: directories, reviews, social media, news and charity raters.
AGGREGATORS = ('facebook.', 'linkedin.', 'instagram.', 'twitter.', 'x.com', 'youtube.', 'reddit.', 'nextdoor.',
               'wikipedia.', 'yelp.', 'yellowpages.', 'mapquest.', 'manta.', 'bbb.org', 'justia.', 'findlaw.',
               'avvo.', 'lawyers.com', 'martindale.', 'guidestar.', 'candid.org', 'charitynavigator.',
               'propublica.', 'causeiq.', 'indeed.', 'glassdoor.', 'ziprecruiter.', 'caring.com', 'aplaceformom.',
               'seniorliving.', 'patch.com', 'google.', 'bing.', 'apple.com')


class _PageText(html.parser.HTMLParser):
    """Visible text of an HTML page, one block per line. Keeps only <main> when the page has one."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.all, self.main, self.skip, self.in_main, self.has_main = [], [], 0, 0, False
        self.foot, self.in_foot = [], 0  # the page footer's own text, kept apart (a group's address is often there)

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS or (tag == 'header' and not self.in_main):
            self.skip += 1
        if tag == 'footer':
            self.in_foot += 1
        if tag == 'main':
            self.in_main += 1
            self.has_main = True
        if tag in BREAK_TAGS:
            self._add('\n')

    def handle_endtag(self, tag):
        if (tag in SKIP_TAGS or (tag == 'header' and not self.in_main)) and self.skip:
            self.skip -= 1
        if tag == 'footer' and self.in_foot:
            self.in_foot -= 1
        if tag == 'main' and self.in_main:
            self.in_main -= 1
        if tag in BREAK_TAGS:
            self._add('\n')

    def handle_data(self, data):
        if not self.skip:
            self._add(data)
        elif self.in_foot and self.skip == self.in_foot:  # inside a footer and nothing else that is skipped
            self.foot.append(data)

    def _add(self, text):
        if self.in_foot and self.skip == self.in_foot:
            self.foot.append(text)
            return
        self.all.append(text)
        if self.in_main:
            self.main.append(text)


def tidy(text):
    lines = [' '.join(line.split()) for line in text.splitlines()]
    out = []
    for line in lines:
        if line or (out and out[-1]):
            out.append(line)
    return '\n'.join(out).strip()


def html_text(markup, keep_footer=False):
    """The page's visible text. With keep_footer, the footer's text follows after FOOTER_MARK, so a check can tell
    a value printed in the page body from one printed only in the site's footer."""
    p = _PageText()
    p.feed(markup)
    p.close()
    text = tidy(''.join(p.main if p.has_main and ''.join(p.main).strip() else p.all))
    foot = tidy(''.join(p.foot)) if keep_footer else ''
    return text + FOOTER_MARK + foot if foot else text


def pdf_text(data):
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return tidy('\n'.join(page.extract_text() or '' for page in reader.pages))


def looks_blocked(text):
    low = text.lower()
    if any(m in low for m in BOT_CHECK):
        return 'shows a bot check'
    if len(text) < 4000 and any(m in low for m in REFUSAL):
        return 'refused the request'
    return None


def site(url):
    host = (urllib.parse.urlsplit(url).hostname or '').lower()
    return host.removeprefix('www.')


def page_links(markup, base):
    """The page's links to other pages of the same site, as (address, link words), in page order."""
    out, seen = [], set()
    for m in re.finditer(r'<a\b[^>]*?\bhref\s*=\s*["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', markup, re.I | re.S):
        href = urllib.parse.urljoin(base, html.unescape(m.group(1)).strip())
        if not href.startswith(('http://', 'https://')) or site(href) != site(base) or href in seen:
            continue
        seen.add(href)
        out.append((href, ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', m.group(2))).split())[:80]))
        if len(out) >= 300:
            break
    return out


def fetch(url, max_chars, keep_footer=False, links=False):
    """One plain request. Any failure, refusal or bot check skips the page; there is no retry or other route. With
    links, an HTML page also gives its links to other pages of the same site (page_links)."""
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT,
                                               'Accept': 'text/html,application/pdf;q=0.9,*/*;q=0.5'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data, ctype, final = r.read(8_000_000), r.headers.get('Content-Type', ''), r.geturl()
    except urllib.error.HTTPError as e:
        return {'url': url, 'ok': False, 'why': f'HTTP {e.code}'}
    except Exception as e:  # noqa: BLE001 - any network failure means the page was not read
        return {'url': url, 'ok': False, 'why': f'did not load ({type(e).__name__})'}
    if site(final) != site(url):
        return {'url': url, 'ok': False, 'why': f'redirected to another site ({urllib.parse.urlsplit(final).hostname})'}
    is_pdf = 'pdf' in ctype.lower() or data[:5] == b'%PDF-'
    try:
        if is_pdf:
            text = pdf_text(data)
        else:
            m = re.search(r'charset=([\w-]+)', ctype)
            markup = data.decode(m.group(1) if m else 'utf-8', errors='replace')
            text = html_text(markup, keep_footer)
    except Exception as e:  # noqa: BLE001
        return {'url': url, 'ok': False, 'why': f'text could not be read ({type(e).__name__})'}
    blocked = looks_blocked(text)
    if blocked:
        return {'url': url, 'ok': False, 'why': blocked}
    if len(text) < 150:
        return {'url': url, 'ok': False, 'why': 'no readable text'}
    cut = len(text) > max_chars
    got = {'url': url, 'ok': True, 'kind': 'pdf' if is_pdf else 'html', 'chars': len(text), 'cut': cut,
           'text': text[:max_chars]}
    if links and not is_pdf:
        got['links'] = page_links(markup, final)
    return got


def find_phone(text, phone):
    """'ok' if the page prints this number as a public line, 'fax' or 'cell' if it labels it so, else 'missing'."""
    d = c.digits(phone)
    if len(d) != 10:
        return 'missing'
    pattern = r'(?<!\d)(?:1\D{0,3})?' + d[:3] + r'\D{0,8}' + d[3:6] + r'\D{0,8}' + d[6:] + r'(?!\d)'
    labels = []
    for m in re.finditer(pattern, text):
        line_start = text.rfind('\n', 0, m.start()) + 1
        before = text[max(line_start, m.start() - 30):m.start()].lower()
        found = re.findall(r'fax|cell|mobile|phone|tel|office|toll|call|main', before)
        labels.append(found[-1] if found else None)
    if not labels:
        return 'missing'
    if any(lab not in ('fax', 'cell', 'mobile') for lab in labels):
        return 'ok'
    return 'fax' if 'fax' in labels else 'cell'


def words(text):
    return re.findall(r'[a-z0-9]+', (text or '').lower())


def printed(text, value):
    """Every word of value appears in the page text (layouts break lines, so word order is not checked)."""
    page = set(words(text))
    return bool(words(value)) and all(w in page for w in words(value))


def fmt_phone(phone):
    d = c.digits(phone)
    return f'{d[:3]}-{d[3:6]}-{d[6:]}' if len(d) == 10 else None


def no_email(value):
    return EMAIL.sub('', value).strip() if isinstance(value, str) else value


def page_of(item, pages):
    idx = item.get('page')
    return pages[idx - 1] if isinstance(idx, int) and 1 <= idx <= len(pages) else None


def check_contact(item, text, problems):
    """The phone, other lines, address and hours Claude gave, each kept only where the page text prints it."""
    phone = fmt_phone(item.get('phone') or '')
    if phone:
        seen = find_phone(text, phone)
        if seen != 'ok':
            problems.append(f'The listed phone {phone} was left out: ' +
                            ('the page labels it a fax' if seen == 'fax' else
                             'the page labels it a cell' if seen == 'cell' else 'it is not printed on the page') + '.')
            phone = None
    others = []
    for p in item.get('other_phones') or []:
        p = fmt_phone(p)
        if p and p != phone and p not in others and find_phone(text, p) == 'ok':
            others.append(p)
    if not phone and others:
        phone = others.pop(0)
    address, hours = no_email(item.get('address')), no_email(item.get('hours'))
    if address and not printed(text, address):
        problems.append('Address left out: not found on the page as listed.')
        address = None
    if hours and not printed(text, hours):
        problems.append('Hours left out: not found on the page as listed.')
        hours = None
    return phone, others, address, hours


def to_row(office, pages, code, agency, counties):
    """Check one office Claude listed against its page and turn it into a harvest row."""
    page = page_of(office, pages)
    text = page['text'] if page else ''
    problems = []
    phone, others, address, hours = check_contact(office, text, problems)
    by_name = {k.lower(): k for k in counties}
    county = by_name.get((office.get('county') or '').strip().lower().removesuffix(' county'))
    county_printed = bool(county and office.get('county_printed') and re.search(rf'\b{re.escape(county)}\b', text))
    scope = office.get('scope')
    if scope == 'statewide':
        county = None
        problems.append('Statewide line, not a local office.')
    elif not county:
        problems.append('County not known from the page.')
    elif not county_printed:
        city = office.get('city') or 'its city'
        problems.append(f'The page gives the city ({city}), not the county; {county} County is where that city is. '
                        'Check before publishing.')
    if not phone:
        problems.append('No public phone found on the page.')
    if office.get('serves'):
        problems.append(f"Serves (as printed): {no_email(office['serves'])}.")
    if office.get('note'):
        problems.append(no_email(office['note']))
    uncertain = not phone or not county or not county_printed
    return {
        'state': code, 'county': county, 'category': 'veterans_office',
        'name': no_email(office.get('office_name')) or agency, 'organization': agency,
        'phone': phone, 'other_phones': others, 'address': address, 'hours': hours,
        'confidence': 'uncertain' if uncertain else 'clear',
        'note': ' '.join(problems) or None,
        'scope': scope, 'source_url': page['url'] if page else None,
    }


def to_topic_row(program, pages, code, topic, counties):
    """Check one program Claude listed (an ombudsman, independent living center or legal aid program) against its page.
    The counties it serves are kept only when they are the state's own and the page names them."""
    page = page_of(program, pages)
    text = page['text'] if page else ''
    problems = []
    phone, others, address, hours = check_contact(program, text, problems)
    by_name = {k.lower(): k for k in counties}
    area, unknown, unprinted = [], [], []
    for n in program.get('counties') or []:
        k = by_name.get(str(n).strip().lower().removesuffix(' county').removesuffix(' parish'))
        if not k:
            unknown.append(str(n))
        elif k not in area:
            area.append(k)
            if not re.search(rf'\b{re.escape(k)}\b', text):
                unprinted.append(k)
    statewide = bool(program.get('statewide'))
    if statewide:
        area = []
        problems.append('Serves the whole state, as the page says.')
    elif not area:
        problems.append('The page does not say which counties it serves.')
    if unknown:
        problems.append(f"Not county names in this state, left out: {', '.join(unknown)}.")
    if unprinted and not statewide:
        problems.append(f"The page does not print these counties: {', '.join(unprinted)}. Check before publishing.")
    if program.get('area_printed'):
        problems.append(f"Serves (as printed): {no_email(program['area_printed'])}.")
    if not phone:
        problems.append('No public phone found on the page.')
    if program.get('note'):
        problems.append(no_email(program['note']))
    name = no_email(program.get('name')) or no_email(program.get('organization'))
    uncertain = not phone or not name or bool(unprinted and not statewide) or (not area and not statewide)
    return {
        'state': code, 'county': area[0] if len(area) == 1 else None, 'category': topic,
        'name': name, 'organization': no_email(program.get('organization')) or name,
        'phone': phone, 'other_phones': others, 'address': address, 'hours': hours,
        'confidence': 'uncertain' if uncertain else 'clear',
        'note': ' '.join(problems) or None,
        'scope': 'statewide' if statewide else ('county' if len(area) == 1 else 'regional'),
        'service_area': area, 'source_url': page['url'] if page else None,
    }


def prompt(state_name, counties, pages):
    system = ('You list public veterans-service contact points from official state pages for a free public guide. '
              'Use only what the pages print; never guess or add a value. Leave out every person\'s name, personal '
              'email, cell and fax number: name each office by its office or program name, never by the person who '
              'staffs it.')
    body = '\n\n'.join(f'=== PAGE {i}: {p["url"]} ===\n{p["text"]}' for i, p in enumerate(pages, 1))
    user = f"""Below is the text of {len(pages)} official {state_name} pages, each headed by its number and address.

List every office or contact point on them where a veteran in {state_name} can get help with benefits (a county, city, regional or state office, or a statewide appointment line) and that has a public phone. One entry per office. For each:
- page: the number of the page it is printed on.
- office_name: the office's name as printed, without any person's name.
- scope: county, city, regional or statewide.
- city: the city in its street address as printed, or null.
- county: the {state_name} county the office is in, one of: {', '.join(counties)}. Null for a statewide line, or when you cannot tell.
- county_printed: true only if the page itself names that county for this office.
- phone: its main public office phone as printed. Not a fax, not a personal cell.
- other_phones: other public office lines printed for it, such as a toll-free line. No fax numbers.
- address: its street address exactly as printed, or null.
- hours: its hours exactly as printed, or null.
- serves: the counties or area the page says it serves, as printed, or null.
- note: anything a person checking this entry should know, or null.

If the pages list no such office, return an empty list.

{body}"""
    return system, [{'role': 'user', 'content': user}]


def topic_prompt(state_name, counties, pages, t):
    system = ('You list public help programs from official pages for a free public guide for veterans, older adults and '
              'people with disabilities. Use only what the pages print; never guess or add a value. Leave out every '
              'person\'s name, personal email, cell and fax number: name each program by its program or office name.')
    body = '\n\n'.join(f'=== PAGE {i}: {p["url"]} ===\n{p["text"]}' for i, p in enumerate(pages, 1))
    user = f"""Below is the text of {len(pages)} pages about {state_name}, each headed by its number and address.

List {t['list']}, as printed on these pages, for {state_name} only, that has a public phone. One entry per program or office (a branch office that prints its own phone and counties is its own entry). For each:
- page: the number of the page it is printed on.
- name: the program or office name as printed, without any person's name.
- organization: the organization that runs it, as printed, or null.
- own_site: true only if this page is the website of that organization itself (not a directory or a list of many organizations).
- phone: its main public phone as printed. Not a fax, not a personal cell.
- other_phones: other public lines printed for it, such as a toll-free or intake line. No fax numbers.
- address: its street address exactly as printed, or null.
- hours: its hours exactly as printed, or null.
- statewide: true only if the page says it serves the whole state.
- counties: the {state_name} counties the page says it serves, each exactly one of: {', '.join(counties)}. Empty when the page names none.
- area_printed: the area it serves as the page words it, when that is not a plain list of counties (a region, a city), or null.
- note: anything a person checking this entry should know, or null.

If the pages list no such program, return an empty list.

{body}"""
    return system, [{'role': 'user', 'content': user}]


def cost_of(cfg, usage):
    """Dollars for one response, from its usage: tokens at the model's price plus any web searches."""
    price = cfg['price_per_mtok']
    cached = getattr(usage, 'cache_creation_input_tokens', 0) or 0
    read = getattr(usage, 'cache_read_input_tokens', 0) or 0
    tool = getattr(usage, 'server_tool_use', None)
    searches = (getattr(tool, 'web_search_requests', 0) or 0) if tool else 0
    dollars = ((usage.input_tokens + 1.25 * cached + 0.1 * read) * price['input'] / 1e6
               + usage.output_tokens * price['output'] / 1e6 + searches * cfg['price_per_search_usd'])
    return dollars, searches


def create(client, **request):
    import anthropic
    try:
        return client.messages.create(thinking={'type': 'between_tools'}, **request)
    except anthropic.BadRequestError as e:
        if 'thinking' not in str(e):
            raise
        return client.messages.create(**request)


def call_claude(cfg, system, messages, schema=SCHEMA, key='offices', max_out=None):
    import anthropic
    client = accounts.client()
    model, max_out = cfg['model'], max_out or cfg['max_output_tokens']
    price = cfg['price_per_mtok']
    counted = client.messages.count_tokens(model=model, system=system, messages=messages).input_tokens
    ceiling = counted * price['input'] / 1e6 + max_out * price['output'] / 1e6
    if ceiling > cfg['max_cost_usd']:
        return None, {'input_tokens': counted, 'output_tokens': 0, 'cost_usd': 0.0, 'ceiling_usd': round(ceiling, 4),
                      'stopped': f'the most this call could cost (${ceiling:.2f}) is over the ${cfg["max_cost_usd"]:.2f} cap'}
    resp = create(client, model=model, max_tokens=max_out, system=system, messages=messages,
                  output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': schema}})
    dollars, _ = cost_of(cfg, resp.usage)
    usage = {'input_tokens': resp.usage.input_tokens, 'output_tokens': resp.usage.output_tokens,
             'ceiling_usd': round(ceiling, 4), 'cost_usd': round(dollars, 4)}
    if resp.stop_reason != 'end_turn':
        usage['stopped'] = f'Claude stopped early ({resp.stop_reason})'
        return None, usage
    text = next((b.text for b in resp.content if b.type == 'text'), '')
    try:
        return json.loads(text)[key], usage
    except (ValueError, KeyError, TypeError):
        usage['stopped'] = 'Claude\'s reply was not the expected list'
        return None, usage


def official(url, suffixes):
    """A lead is kept only on a government host: search results are leads, never sources by themselves."""
    parts, host = urllib.parse.urlsplit(url), site(url)
    return parts.scheme in ('http', 'https') and any(
        host.endswith(sfx) if sfx.startswith('.') else host == sfx or host.endswith('.' + sfx) for sfx in suffixes)


def reply_list(text, key):
    """The list under key in the last JSON object of Claude's reply that has it ({"pages": [...]} at the end of a search
    reply). The object may be compact or spread over lines, and inside a code fence; anything else gives []."""
    found = []
    for m in re.finditer(r'\{\s*"' + re.escape(key) + r'"\s*:', text or ''):
        try:
            obj = json.JSONDecoder().raw_decode(text[m.start():])[0]
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get(key), list):
            found = obj[key]
    return found


def parse_leads(text, counties):
    """The {"pages": [...]} object at the end of Claude's search reply, matched to the state's county names."""
    found = reply_list(text, 'pages')
    by_name = {k.lower(): k for k in counties}
    leads, seen = [], set()
    for item in found if isinstance(found, list) else []:
        if not isinstance(item, dict):
            continue
        county = by_name.get(str(item.get('county') or '').strip().lower().removesuffix(' county'))
        url = str(item.get('url') or '').strip()
        if county and url and (county, url) not in seen:
            seen.add((county, url))
            leads.append({'county': county, 'url': url})
    return leads


def search_prompt(state_name, counties, unit):
    system = ('You find official government web pages for a free public guide for veterans. Name only a page on a '
              f'{unit} government\'s own website or a state government website, never a news story, a directory '
              'company, a social media page or a private group\'s page. Never guess an address.')
    user = f"""For each {state_name} {unit} below, find the official page that gives the phone number of the {unit}'s veterans service officer or veterans office.

Work efficiently: first search once for a single official page that lists the veterans service officers for many {state_name} {unit}s (from the state veterans agency, or the state association of {unit}s if it is a government body); if you find one, give it for every {unit} it covers. Then search the {unit}s still missing, one search each, on the {unit} government's own website. Where the {unit}'s own site has no such page, a {state_name} state government page that names where that {unit}'s veterans get help in person (an office or an outreach schedule) is acceptable. Skip a {unit} rather than guess.

{unit.capitalize()}s: {', '.join(counties)}

End your reply with one JSON object and nothing after it:
{{"pages": [{{"county": "<{unit} name>", "url": "<page address>"}}]}}
Leave out a {unit} when you found no such page. Give each address exactly as the search returned it."""
    return system, user


def discover(cfg, state_name, counties, run, unit='county'):
    """Ask Claude, with its web search tool, for each county's official veterans-service page, a few counties per call.
    Returns the leads and what the search cost; stops at the state's search cap."""
    d = cfg['discover']
    client = accounts.client()
    tools = [{'type': d['tool'], 'name': 'web_search', 'max_uses': d['max_searches']}]
    leads, spent, searches, calls, why = [], 0.0, 0, 0, None
    step = d['counties_per_search']
    for i in range(0, len(counties), step):
        if spent >= d['max_cost_usd']:
            why = f'search stopped at its ${d["max_cost_usd"]:.2f} cap with {len(counties) - i} counties not searched'
            break
        chunk = counties[i:i + step]
        system, user = search_prompt(state_name, chunk, unit)
        text, use = search(cfg, client, tools, system, user, run, d['max_cost_usd'] - spent)
        calls, searches, spent = calls + use['calls'], searches + use['searches'], spent + use['cost_usd']
        why = use['stopped'] or why
        leads += parse_leads(text, counties)
    return leads, {'calls': calls, 'searches': searches, 'cost_usd': round(spent, 4), 'stopped': why}


def search(cfg, client, tools, system, user, run, cap):
    """One web-search conversation, continued past pause_turn up to max_continuations or until it costs cap.
    Every response is added to run as it is paid for. Returns the final text and what it used."""
    d = cfg['discover']
    messages, text, spent, searches, calls, why = [{'role': 'user', 'content': user}], '', 0.0, 0, 0, None
    for _ in range(d['max_continuations'] + 1):
        resp = create(client, model=cfg['model'], max_tokens=d['max_output_tokens'], system=system,
                      messages=messages, tools=tools, output_config={'effort': 'low'})
        calls += 1
        dollars, n = cost_of(cfg, resp.usage)
        spent, searches = spent + dollars, searches + n
        run.update(calls=run['calls'] + 1, searches=run['searches'] + n, cost_usd=round(run['cost_usd'] + dollars, 4))
        text = ''.join(b.text for b in resp.content if b.type == 'text')
        if resp.stop_reason != 'pause_turn' or spent >= cap:
            if resp.stop_reason not in ('end_turn', 'pause_turn'):
                why = f'a search stopped early ({resp.stop_reason})'
            break
        messages = [messages[0], {'role': 'assistant', 'content': resp.content}]
    return text, {'calls': calls, 'searches': searches, 'cost_usd': spent, 'stopped': why}


def parse_topic_leads(text):
    """The {"pages": [{"url": ...}]} object at the end of a topic search reply: page addresses, each once."""
    found = reply_list(text, 'pages')
    urls = []
    for item in found if isinstance(found, list) else []:
        url = str(item.get('url') or '').strip() if isinstance(item, dict) else ''
        if url and url not in urls:
            urls.append(url)
    return urls


def topic_search_prompt(state_name, t):
    system = ('You find official web pages for a free public guide for veterans, older adults and people with '
              'disabilities. Name a page only on a government website, on the national directory or resource center '
              'named below, or on the program\'s own website; never a news story, a directory company, a review site, '
              'a social media page or a page that only links elsewhere. Never guess an address.')
    user = f"""Find {t['find'].format(state=state_name)}

Work efficiently: first search for one official list that covers the whole state; then, only where that list leaves out the phone or the counties served, search for the program's own page that gives them. Give at most {t.get('max_leads', 12)} pages.

End your reply with one JSON object and nothing after it:
{{"pages": [{{"url": "<page address>", "covers": "<which program or programs it gives>"}}]}}
Give each address exactly as the search returned it."""
    return system, user


def discover_topic(cfg, state_name, t, run):
    d = cfg['discover']
    client = accounts.client()
    tools = [{'type': d['tool'], 'name': 'web_search', 'max_uses': d['max_searches']}]
    system, user = topic_search_prompt(state_name, t)
    text, use = search(cfg, client, tools, system, user, run, d['max_cost_usd'])
    use['cost_usd'] = round(use['cost_usd'], 4)
    return parse_topic_leads(text), use


def aggregator(url):
    host = site(url)
    return any(a in host for a in AGGREGATORS)


def county_host(url, county):
    """A host that carries the county's name and the word county (lemhicountyidaho.org): likely the county's own site,
    read but flagged for a person, since only a .gov address proves it."""
    host = site(url).replace('-', '')
    name = re.sub(r'[^a-z]', '', county.lower())
    return bool(name) and name in host and ('county' in host or 'borough' in host or 'parish' in host)


def report(lines):
    print('\n'.join(lines))
    path = os.environ.get('GITHUB_STEP_SUMMARY')
    if path:
        with open(path, 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')


def output(**values):
    path = os.environ.get('GITHUB_OUTPUT')
    if path:
        with open(path, 'a', encoding='utf-8') as f:
            for k, v in values.items():
                f.write(f'{k}={v}\n')


def statewide_only(published):
    """Counties whose published card is only the state agency's statewide line."""
    served = {o.get('county') for o in published if c.office_class(o) in ('local', 'regional')}
    return sorted({o['county'] for o in published if o.get('county')} - served)


def batches(pages, limit):
    group, size = [], 0
    for p in pages:
        if group and size + len(p['text']) > limit:
            yield group
            group, size = [], 0
        group.append(p)
        size += len(p['text'])
    if group:
        yield group


def read_ledger():
    return c.read(LEDGER) if LEDGER.exists() else {'about': '', 'runs': []}


def spent(ledger):
    """Dollars in the ledger on every key (data/mining/claude-accounts.json limits each key)."""
    return accounts.spent(ledger)


def read_pages(wanted, max_chars, keep_footer=False, links=False):
    pages = []
    for w in wanted:
        got = fetch(w['url'], max_chars, keep_footer, links)
        got.update(county_lead=w.get('county'), found_by=w['found_by'])
        pages.append(got)
    return pages


def page_table(pages, not_taken, lines, run):
    """Add the table of pages read, skipped and not taken to the report lines, and count them in run."""
    lines += ['', '| Page | Lead for | Read |', '|---|---|---|']
    for p in pages:
        status = (f"yes, {p['kind']}, {p['chars']:,} characters" + (', cut to the cap' if p['cut'] else '')
                  if p['ok'] else f"skipped: {p['why']}")
        lines.append(f"| {p['url']} | {p['county_lead'] or ''} | {status} |")
    for n in not_taken:
        lines.append(f"| {n['url']} | {n.get('county') or ''} | not taken: {n['why']} |")
    lines.append('')
    run.update(pages_found=len(pages), pages_read=sum(p['ok'] for p in pages), leads_not_taken=len(not_taken))


def save_harvest(source_id, code, today, harvest, rows, lines, run):
    """Write the harvest (a second pass the same day keeps the first), then report each row's candidate status."""
    path = c.MINING / 'harvest' / f'{source_id}-{code.lower()}-{today}.json'
    n = 2
    while path.exists():
        path = c.MINING / 'harvest' / f'{source_id}-{code.lower()}-{today}-{n}.json'
        n += 1
    c.write_json(path, harvest)
    run['harvest'] = path.relative_to(c.ROOT).as_posix()
    import candidates
    status = [r['status'] for r in candidates.rows() if r['harvest_file'] == path.name]
    lines += ['', f'Wrote {run["harvest"]} with {len(rows)} rows.', '',
              '| Status | County | Name | Phone | Address | Note |', '|---|---|---|---|---|---|']
    counts = {}
    for i, r in enumerate(rows):
        st = status[i] if i < len(status) else ''
        counts[st or 'unmatched'] = counts.get(st or 'unmatched', 0) + 1
        lines.append('| ' + ' | '.join(str(v or '').replace('|', '/') for v in
                                       (st, r['county'], r['name'], r['phone'], r['address'], r['note'])) + ' |')
    run['statuses'] = counts
    report(lines)


def run_state(code, cfg, today, run, dry_run=False):
    """Find, read and list one state's offices, filling run (its ledger entry) as the money is spent."""
    entry = next((s for s in c.registry() if s['code'] == code), None)
    state_cfg = cfg['states'].get(code)
    if not entry or not state_cfg:
        run['status'] = 'not configured'
        return run
    lines = [f'## Claude harvest: {entry["name"]} ({today})', '']
    if state_cfg.get('skip'):
        report(lines + [f"Skipped: {state_cfg['skip']}", ''])
        run.update(status='skipped', why=state_cfg['skip'])
        return run
    published = c.read(c.ROOT / entry['offices'])
    published = published if isinstance(published, list) else published.get('offices', [])
    counties = sorted({o['county'] for o in published if o.get('county')})
    missing = statewide_only(published)
    run['counties_on_statewide_line'] = len(missing)

    wanted = [{'url': u, 'county': None, 'found_by': 'config'} for u in state_cfg.get('pages', [])]
    not_taken = []
    if state_cfg.get('discover') and missing and not dry_run:
        leads, use = discover(cfg, entry['name'], missing, run, state_cfg.get('unit', 'county'))
        lines.append(f"Search: {use['searches']} web searches in {use['calls']} call(s), ${use['cost_usd']:.3f}, "
                     f"{len(leads)} leads for {len(missing)} counties on the statewide line"
                     + (f" ({use['stopped']})" if use['stopped'] else '') + '.')
        known = {w['url']: w for w in wanted}
        for lead in leads:
            if lead['url'] in known:
                if lead['county'] not in (known[lead['url']]['county'] or ''):
                    known[lead['url']]['county'] = ', '.join(filter(None, [known[lead['url']]['county'], lead['county']]))
                continue
            if official(lead['url'], cfg['discover']['official_suffixes'] + state_cfg.get('official_hosts', [])):
                found_by = 'search'
            elif county_host(lead['url'], lead['county']):
                found_by = 'search, county-named host'
            else:
                if lead not in [{'county': n['county'], 'url': n['url']} for n in not_taken]:
                    not_taken.append({**lead, 'why': 'not a government host'})
                continue
            known[lead['url']] = {**lead, 'found_by': found_by}
            wanted.append(known[lead['url']])
        for extra in wanted[cfg['discover']['max_pages']:]:
            not_taken.append({'county': extra['county'], 'url': extra['url'], 'why': 'over the page limit'})
        wanted = wanted[:cfg['discover']['max_pages']]

    pages = read_pages(wanted, cfg['max_chars_per_page'])
    page_table(pages, not_taken, lines, run)
    read = [p for p in pages if p['ok']]
    if not read:
        report(lines + ['No page could be read, so nothing was listed or written.'])
        run['status'] = 'nothing read' if pages else 'no pages found'
        return run
    if dry_run:
        report(lines + [f"Dry run: about {sum(len(p['text']) for p in read) // 3:,} input tokens; Claude was not called."])
        run['status'] = 'dry run'
        return run

    rows, stopped = [], None
    for group in batches(read, cfg['batch_chars']):
        system, messages = prompt(entry['name'], counties, group)
        offices, usage = call_claude(cfg, system, messages)
        run['calls'] += 1
        run['cost_usd'] = round(run['cost_usd'] + usage.get('cost_usd', 0), 4)
        if offices is None:
            stopped = usage['stopped']
            break
        for o in offices:
            row = to_row(o, group, code, state_cfg['agency'], counties)
            page = next((p for p in group if p['url'] == row['source_url']), {})
            if row['county'] and page.get('county_lead') == row['county']:
                row['organization'] = f"{row['county']} {state_cfg.get('unit', 'county').title()}"
            if page.get('found_by') == 'search, county-named host':
                row['confidence'] = 'uncertain'
                row['note'] = (f"Read from {site(row['source_url'])}, not a .gov address: check that it is the "
                               f"county's own site. " + (row['note'] or '')).strip()
            rows.append(row)
    lines.append(f"Model {cfg['model']}: {run['calls']} call(s), ${run['cost_usd']:.3f} for this state.")
    if stopped:
        lines.append(f'Stopped: {stopped}.')
    run['rows'] = len(rows)
    if not rows:
        report(lines + ['', 'Claude listed no office with a public phone on the pages read; nothing was written.'])
        run['status'] = 'stopped' if stopped else 'no offices listed'
        return run

    skipped = [p for p in pages if not p['ok']]
    searched = any(p['found_by'].startswith('search') for p in pages)
    harvest = {
        'source_id': SOURCE_ID,
        'source_url': read[0]['url'],
        'source_title': f"{state_cfg['agency']}: veterans office pages",
        'linked_from': state_cfg.get('linked_from'),
        'retrieved_on': today,
        'review_method': REVIEW_METHOD,
        'read_by': f"scripts/mining/harvest_with_claude.py with {cfg['model']}",
        'how_read': (
            (f"Claude's web search suggested a county government page for counties that showed only the statewide "
             f"line; search results were treated as leads: addresses on a government host were read, a host carrying the "
             f"county's name was read but its rows marked uncertain, and other hosts were not taken. "
             if searched else '')
            + f"The job fetched each page itself on {today} and took its text"
            + (' (PDF text extracted)' if any(p['kind'] == 'pdf' for p in read) else '')
            + (f" (long pages cut at {cfg['max_chars_per_page']:,} characters)" if any(p['cut'] for p in read) else '')
            + '. '
            + f"Claude ({cfg['model']}) listed the offices from that text. The script then checked every phone, "
            'address and hours value against the page text: a value it could not find is left out, fax and cell lines '
            'are dropped, and a row with no phone, or whose county the page does not name, is uncertain. Claude was '
            'told to leave out personal names, emails, cell and fax numbers, and the script drops any email. '
            + (f"Skipped, not read: {'; '.join(p['url'] + ' (' + p['why'] + ')' for p in skipped)}. " if skipped else '')
            + (f"Not taken: {'; '.join(n['url'] + ' (' + n['why'] + ')' for n in not_taken)}. " if not_taken else '')
            + 'A person checks every row before anything is published.'),
        'pages': [{k: p[k] for k in ('url', 'ok', 'why', 'kind', 'chars', 'cut', 'county_lead', 'found_by') if k in p}
                  for p in pages],
        'leads_not_taken': not_taken,
        'rows': rows,
    }
    run['status'] = 'stopped' if stopped else 'harvested'
    save_harvest(SOURCE_ID, code, today, harvest, rows, lines, run)
    return run


def topic_pass(cfg, code, topic):
    """A topic's pass for one state: its "passes" entry for that state, else the topic's "pass" (default 1)."""
    t = cfg.get('topics', {}).get(topic, {})
    return t.get('passes', {}).get(code, t.get('pass', 1))


def run_topic(code, topic, cfg, today, run, dry_run=False):
    """Find, read and list one state's programs of one topic (ombudsman, independent living, legal aid)."""
    entry = next((s for s in c.registry() if s['code'] == code), None)
    t = cfg.get('topics', {}).get(topic)
    if not entry or not t:
        run['status'] = 'not configured'
        return run
    lines = [f"## Claude harvest: {entry['name']}, {t['label']} ({today})", '']
    _, records = c.state_records(entry)
    listed = [r for r in records if (r.get('regional_role') or r.get('resource_role')) == topic]
    if len(listed) >= t.get('thin_below', 1):  # a state already this well covered is passed over at no cost
        report(lines + [f"Passed over: {entry['name']} already publishes {len(listed)} {t['label']} records.", ''])
        run.update(status='already listed', listed=len(listed))
        return run
    published = c.read(c.ROOT / entry['offices'])
    published = published if isinstance(published, list) else published.get('offices', [])
    counties = sorted({o['county'] for o in published if o.get('county')})
    hosts = (cfg['discover']['official_suffixes'] + t.get('official_hosts', [])
             + cfg['states'].get(code, {}).get('official_hosts', []))

    max_chars = t.get('max_chars_per_page', cfg['max_chars_per_page'])
    pages = read_pages([{'url': u.format(code=code.lower()), 'found_by': 'config'}
                        for u in t.get('pages', []) + t.get('state_pages', {}).get(code, [])],
                       max_chars)
    wanted, not_taken = [], []
    search_now = ((t.get('discover') and code not in t.get('pages_only', []))
                  or (t.get('discover_if_unread') and not any(p['ok'] for p in pages)))
    if search_now and not dry_run:
        leads, use = discover_topic(cfg, entry['name'], t, run)
        lines.append(f"Search: {use['searches']} web searches in {use['calls']} call(s), ${use['cost_usd']:.3f}, "
                     f"{len(leads)} pages suggested" + (f" ({use['stopped']})" if use['stopped'] else '') + '.')
        for url in leads:
            if url in [w['url'] for w in wanted] + [p['url'] for p in pages]:
                continue
            if official(url, hosts):
                wanted.append({'url': url, 'found_by': 'search'})
            elif t.get('own_sites') and urllib.parse.urlsplit(url).scheme == 'https' and not aggregator(url):
                wanted.append({'url': url, 'found_by': 'search, program site'})
            else:
                not_taken.append({'url': url, 'why': 'not an official, directory or program host'})
        for extra in wanted[cfg['discover']['max_pages']:]:
            not_taken.append({'url': extra['url'], 'why': 'over the page limit'})
        wanted = wanted[:cfg['discover']['max_pages']]

    pages += read_pages(wanted, max_chars)
    page_table(pages, not_taken, lines, run)
    read = [p for p in pages if p['ok']]
    if not read:
        report(lines + ['No page could be read, so nothing was listed or written.'])
        run['status'] = 'nothing read' if pages else 'no pages found'
        return run
    if dry_run:
        report(lines + [f"Dry run: about {sum(len(p['text']) for p in read) // 3:,} input tokens; Claude was not called."])
        run['status'] = 'dry run'
        return run

    rows, stopped = [], None
    for group in batches(read, cfg['batch_chars']):
        system, messages = topic_prompt(entry['name'], counties, group, t)
        programs, usage = call_claude(cfg, system, messages, TOPIC_SCHEMA, 'programs', t.get('max_output_tokens'))
        run['calls'] += 1
        run['cost_usd'] = round(run['cost_usd'] + usage.get('cost_usd', 0), 4)
        if programs is None:
            stopped = usage['stopped']
            break
        for prog in programs:
            row = to_topic_row(prog, group, code, topic, counties)
            page = next((p for p in group if p['url'] == row['source_url']), {})
            if page.get('found_by') == 'search, program site':
                own = prog.get('own_site') and printed(page.get('text', ''), row['organization'] or '')
                if own:
                    row['note'] = (f"Read from the program's own site ({site(row['source_url'])}). "
                                   + (row['note'] or '')).strip()
                else:
                    row['confidence'] = 'uncertain'
                    row['note'] = (f"Read from {site(row['source_url'])}, not a government or directory site, and not "
                                   "shown to be the program's own: check before publishing. " + (row['note'] or '')).strip()
            rows.append(row)
    lines.append(f"Model {cfg['model']}: {run['calls']} call(s), ${run['cost_usd']:.3f} for this state.")
    if stopped:
        lines.append(f'Stopped: {stopped}.')
    run['rows'] = len(rows)
    if not rows:
        report(lines + ['', f"Claude listed no {t['label']} with a public phone on the pages read; nothing was written."])
        run['status'] = 'stopped' if stopped else 'none listed'
        return run

    skipped = [p for p in pages if not p['ok']]
    searched = any(p['found_by'].startswith('search') for p in pages)
    harvest = {
        'source_id': t['source_id'],
        'source_url': read[0]['url'],
        'source_title': f"{entry['name']} {t['label']}: official and program pages",
        'linked_from': None,
        'retrieved_on': today,
        'review_method': t['review_method'],
        'read_by': f"scripts/mining/harvest_with_claude.py with {cfg['model']}",
        'how_read': (
            (f"Claude's web search suggested pages for {entry['name']}'s {t['label']}; search results were treated as "
             "leads: pages on a government host or a directory named in the job's settings were read, a program's own "
             "site was read but its rows marked uncertain unless the page was that program's own and named it, and "
             "other hosts were not taken. " if searched else '')
            + f"The job fetched each page itself on {today} and took its text"
            + (' (PDF text extracted)' if any(p['kind'] == 'pdf' for p in read) else '')
            + (' (long pages cut at the character cap)' if any(p['cut'] for p in read) else '')
            + '. '
            + f"Claude ({cfg['model']}) listed the programs from that text. The script then checked every phone, "
            'address and hours value against the page text and kept a county only when it is one of the state\'s and '
            'the page prints it: a value it could not find is left out, fax and cell lines are dropped, and a row with '
            'no phone, or with counties served that the page does not give, is uncertain. Claude was told to leave out '
            'personal names, emails, cell and fax numbers, and the script drops any email. '
            + (f"Skipped, not read: {'; '.join(p['url'] + ' (' + p['why'] + ')' for p in skipped)}. " if skipped else '')
            + (f"Not taken: {'; '.join(n['url'] + ' (' + n['why'] + ')' for n in not_taken)}. " if not_taken else '')
            + 'A person checks every row before anything is published.'),
        'pages': [{k: p[k] for k in ('url', 'ok', 'why', 'kind', 'chars', 'cut', 'found_by') if k in p} for p in pages],
        'leads_not_taken': not_taken,
        'rows': rows,
    }
    run['status'] = 'stopped' if stopped else 'harvested'
    save_harvest(t['source_id'], code, today, harvest, rows, lines, run)
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('state', nargs='?', help='a state code, or state:topic such as MI:legal_aid')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    cfg = c.read(CONFIG)
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    ledger = read_ledger()
    def done(item):  # a state (or state:topic) runs once per "pass" set in its settings
        code, _, topic = item.partition(':')
        want = topic_pass(cfg, code, topic) if topic else cfg['states'].get(code, {}).get('pass', 1)
        return any(r.get('job', 'guide') == 'guide' and r['state'] == code and r.get('topic', '') == topic
                   and r.get('pass', 1) >= want and r.get('status') != 'error' for r in ledger['runs'])
    if args.state:
        code, _, topic = args.state.partition(':')
        queue = [code.upper() + (':' + topic if topic else '')]
    else:
        queue = [q for q in cfg['queue'] + cfg.get('topic_queue', []) if not done(q)]
    output(states=' '.join(q.replace(':', '-').replace('_', '-') for q in queue))
    errors, started, empty, retried = 0, datetime.datetime.now(), set(), set()
    queue = list(queue)
    while queue:
        item = queue.pop(0)
        code, _, topic = item.partition(':')
        minutes = (datetime.datetime.now() - started).total_seconds() / 60
        if minutes > cfg['max_minutes']:
            report([f"Stopped before {item}: this run has taken {minutes:.0f} minutes; the next push picks it up."])
            break
        acct, why = accounts.pick(ledger, today, cfg['state_reserve_usd'], empty)
        if not acct and not args.dry_run:
            report([f"Stopped before {item}: no key has room for a state that can cost up to "
                    f"${cfg['state_reserve_usd']:.2f} ({'; '.join(why)})."])
            break
        run = {'state': code, 'date': today, 'calls': 0, 'searches': 0, 'cost_usd': 0.0,
               'key': acct['secret'] if acct else accounts.DEFAULT_KEY}
        if topic:
            run.update(topic=topic, **{'pass': topic_pass(cfg, code, topic)})
        else:
            run['pass'] = cfg['states'].get(code, {}).get('pass', 1)
        try:
            if topic:
                run_topic(code, topic, cfg, today, run, args.dry_run)
            else:
                run_state(code, cfg, today, run, args.dry_run)
        except Exception as e:  # noqa: BLE001 - record what was spent, then go on or stop
            run.update(status='error', error=f'{type(e).__name__}: {str(e)[:300]}')
            if accounts.out_of_credit(e) and item not in retried:
                # That organization's credit is used up: try this state once more on the next key.
                empty.add(run['key'])
                retried.add(item)
                queue.insert(0, item)
                report([f"{item}: the {run['key']} credit ran out; moving to the next key."])
            else:
                report([f'{item} stopped with an error: {run["error"]}'])
                errors += 1
        else:
            errors = 0
        if args.dry_run:
            continue
        ledger['runs'].append(run)
        c.write_json(LEDGER, ledger)
        print(f"{item}: {run['status']}, ${run['cost_usd']:.3f} on {run['key']}; ledger total ${spent(ledger):.2f}")
        if errors >= 2:
            report(['Stopped: two states in a row ended with an error.'])
            break
    report([f"Spend ledger by key: {accounts.summary(ledger)}."])


if __name__ == '__main__':
    main()
