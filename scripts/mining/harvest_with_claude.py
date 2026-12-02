"""Draft harvest files from official veterans-office pages, with Claude listing the offices.

    python3 scripts/mining/harvest_with_claude.py ID            # one state: find and read its pages, write the harvest
    python3 scripts/mining/harvest_with_claude.py ID --dry-run  # size the configured pages only: no Claude call, no cost
    python3 scripts/mining/harvest_with_claude.py               # every state in "queue" not yet in the spend ledger

Settings are in data/mining/claude-harvest.json; every run is added to data/mining/claude-harvest-spend.json, and the
job stops before the next state when the ledger's total would pass "budget_usd" or the date reaches "stop_on".

For a state marked "discover", Claude's web search names, for each county that still shows only the statewide line,
the county government page that gives its veterans service officer. Those are leads: only addresses on a government
host (.gov, .us, .mil) are kept, and the script reads each page itself. Configured "pages" are read the same way. A page
that fails to load, refuses the request or shows a bot check is skipped and noted, never worked around.

The text of the pages that loaded goes to Claude in a few Messages API calls on the ANTHROPIC_API_KEY key; a call is
refused when the most it could cost is over "max_cost_usd". The script then checks every phone, address and hours value
Claude returns against the page text: a value it cannot find is left out, fax and cell lines are dropped, and a row
with no phone, or whose county the page does not name, is `uncertain`. Claude is told to leave out personal names, and
the script drops any email. The harvest is a draft for a person; candidates.py and the review decide what is published.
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

import common as c

CONFIG = c.MINING / 'claude-harvest.json'
LEDGER = c.MINING / 'claude-harvest-spend.json'
SOURCE_ID = 'state-veterans-agency-county-directories'
REVIEW_METHOD = 'full_official_page_text'
USER_AGENT = 'VeteranResourceGuide-mining/1.0 (+https://guide.vethomeguard.org)'
BOT_CHECK = ('captcha', 'cf-chl', 'are you a robot', 'verify you are human', 'checking your browser')
REFUSAL = ('access denied', 'attention required', 'request unsuccessful', 'request blocked', 'just a moment...',
           'enable javascript and cookies')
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


class _PageText(html.parser.HTMLParser):
    """Visible text of an HTML page, one block per line. Keeps only <main> when the page has one."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.all, self.main, self.skip, self.in_main, self.has_main = [], [], 0, 0, False

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS or (tag == 'header' and not self.in_main):
            self.skip += 1
        if tag == 'main':
            self.in_main += 1
            self.has_main = True
        if tag in BREAK_TAGS:
            self._add('\n')

    def handle_endtag(self, tag):
        if (tag in SKIP_TAGS or (tag == 'header' and not self.in_main)) and self.skip:
            self.skip -= 1
        if tag == 'main' and self.in_main:
            self.in_main -= 1
        if tag in BREAK_TAGS:
            self._add('\n')

    def handle_data(self, data):
        if not self.skip:
            self._add(data)

    def _add(self, text):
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


def html_text(markup):
    p = _PageText()
    p.feed(markup)
    p.close()
    return tidy(''.join(p.main if p.has_main and ''.join(p.main).strip() else p.all))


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


def fetch(url, max_chars):
    """One plain request. Any failure, refusal or bot check skips the page; there is no retry or other route."""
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
            text = html_text(data.decode(m.group(1) if m else 'utf-8', errors='replace'))
    except Exception as e:  # noqa: BLE001
        return {'url': url, 'ok': False, 'why': f'text could not be read ({type(e).__name__})'}
    blocked = looks_blocked(text)
    if blocked:
        return {'url': url, 'ok': False, 'why': blocked}
    if len(text) < 150:
        return {'url': url, 'ok': False, 'why': 'no readable text'}
    cut = len(text) > max_chars
    return {'url': url, 'ok': True, 'kind': 'pdf' if is_pdf else 'html', 'chars': len(text), 'cut': cut,
            'text': text[:max_chars]}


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


def to_row(office, pages, code, agency, counties):
    """Check one office Claude listed against its page and turn it into a harvest row."""
    idx = office.get('page')
    page = pages[idx - 1] if isinstance(idx, int) and 1 <= idx <= len(pages) else None
    text = page['text'] if page else ''
    problems = []
    phone = fmt_phone(office.get('phone') or '')
    if phone:
        seen = find_phone(text, phone)
        if seen != 'ok':
            problems.append(f'The listed phone {phone} was left out: ' +
                            ('the page labels it a fax' if seen == 'fax' else
                             'the page labels it a cell' if seen == 'cell' else 'it is not printed on the page') + '.')
            phone = None
    others = []
    for p in office.get('other_phones') or []:
        p = fmt_phone(p)
        if p and p != phone and p not in others and find_phone(text, p) == 'ok':
            others.append(p)
    if not phone and others:
        phone = others.pop(0)
    address, hours = no_email(office.get('address')), no_email(office.get('hours'))
    if address and not printed(text, address):
        problems.append('Address left out: not found on the page as listed.')
        address = None
    if hours and not printed(text, hours):
        problems.append('Hours left out: not found on the page as listed.')
        hours = None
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


def call_claude(cfg, system, messages):
    import anthropic
    client = anthropic.Anthropic()
    model, max_out = cfg['model'], cfg['max_output_tokens']
    price = cfg['price_per_mtok']
    counted = client.messages.count_tokens(model=model, system=system, messages=messages).input_tokens
    ceiling = counted * price['input'] / 1e6 + max_out * price['output'] / 1e6
    if ceiling > cfg['max_cost_usd']:
        return None, {'input_tokens': counted, 'output_tokens': 0, 'cost_usd': 0.0, 'ceiling_usd': round(ceiling, 4),
                      'stopped': f'the most this call could cost (${ceiling:.2f}) is over the ${cfg["max_cost_usd"]:.2f} cap'}
    resp = create(client, model=model, max_tokens=max_out, system=system, messages=messages,
                  output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA}})
    dollars, _ = cost_of(cfg, resp.usage)
    usage = {'input_tokens': resp.usage.input_tokens, 'output_tokens': resp.usage.output_tokens,
             'ceiling_usd': round(ceiling, 4), 'cost_usd': round(dollars, 4)}
    if resp.stop_reason != 'end_turn':
        usage['stopped'] = f'Claude stopped early ({resp.stop_reason})'
        return None, usage
    text = next((b.text for b in resp.content if b.type == 'text'), '')
    try:
        return json.loads(text)['offices'], usage
    except (ValueError, KeyError, TypeError):
        usage['stopped'] = 'Claude\'s reply was not the expected list'
        return None, usage


def official(url, suffixes):
    """A lead is kept only on a government host: search results are leads, never sources by themselves."""
    parts, host = urllib.parse.urlsplit(url), site(url)
    return parts.scheme in ('http', 'https') and any(
        host.endswith(sfx) if sfx.startswith('.') else host == sfx or host.endswith('.' + sfx) for sfx in suffixes)


def parse_leads(text, counties):
    """The {"pages": [...]} object at the end of Claude's search reply, matched to the state's county names."""
    start = text.rfind('{"pages"')
    if start < 0:
        start = text.rfind('{')
    try:
        found = json.JSONDecoder().raw_decode(text[start:])[0].get('pages', []) if start >= 0 else []
    except (ValueError, AttributeError):
        return []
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
    client = __import__('anthropic').Anthropic()
    tools = [{'type': d['tool'], 'name': 'web_search', 'max_uses': d['max_searches']}]
    leads, spent, searches, calls, why = [], 0.0, 0, 0, None
    step = d['counties_per_search']
    for i in range(0, len(counties), step):
        if spent >= d['max_cost_usd']:
            why = f'search stopped at its ${d["max_cost_usd"]:.2f} cap with {len(counties) - i} counties not searched'
            break
        chunk = counties[i:i + step]
        system, user = search_prompt(state_name, chunk, unit)
        messages, text = [{'role': 'user', 'content': user}], ''
        for _ in range(d['max_continuations'] + 1):
            resp = create(client, model=cfg['model'], max_tokens=d['max_output_tokens'], system=system,
                          messages=messages, tools=tools, output_config={'effort': 'low'})
            calls += 1
            dollars, n = cost_of(cfg, resp.usage)
            spent, searches = spent + dollars, searches + n
            run.update(calls=run['calls'] + 1, searches=run['searches'] + n,
                       cost_usd=round(run['cost_usd'] + dollars, 4))
            text = ''.join(b.text for b in resp.content if b.type == 'text')
            if resp.stop_reason != 'pause_turn' or spent >= d['max_cost_usd']:
                if resp.stop_reason not in ('end_turn', 'pause_turn'):
                    why = f'a search stopped early ({resp.stop_reason})'
                break
            messages = [messages[0], {'role': 'assistant', 'content': resp.content}]
        leads += parse_leads(text, counties)
    return leads, {'calls': calls, 'searches': searches, 'cost_usd': round(spent, 4), 'stopped': why}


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
    return round(sum(r.get('cost_usd', 0) for r in ledger['runs']), 4)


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

    pages = []
    for w in wanted:
        got = fetch(w['url'], cfg['max_chars_per_page'])
        got.update(county_lead=w['county'], found_by=w['found_by'])
        pages.append(got)
    read = [p for p in pages if p['ok']]
    lines += ['', '| Page | Lead for | Read |', '|---|---|---|']
    for p in pages:
        status = (f"yes, {p['kind']}, {p['chars']:,} characters" + (', cut to the cap' if p['cut'] else '')
                  if p['ok'] else f"skipped: {p['why']}")
        lines.append(f"| {p['url']} | {p['county_lead'] or ''} | {status} |")
    for n in not_taken:
        lines.append(f"| {n['url']} | {n['county'] or ''} | not taken: {n['why']} |")
    lines.append('')
    run.update(pages_found=len(pages), pages_read=len(read), leads_not_taken=len(not_taken))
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
    path = c.MINING / 'harvest' / f'{SOURCE_ID}-{code.lower()}-{today}.json'
    n = 2
    while path.exists():  # a second pass the same day keeps the first harvest
        path = c.MINING / 'harvest' / f'{SOURCE_ID}-{code.lower()}-{today}-{n}.json'
        n += 1
    c.write_json(path, harvest)
    run['harvest'] = path.relative_to(c.ROOT).as_posix()
    run['status'] = 'stopped' if stopped else 'harvested'

    import candidates
    status = {(r['county'], r['phone'], r['name']): r['status'] for r in candidates.rows()
              if r['source_id'] == SOURCE_ID and r['retrieved_on'] == today and r['state'] == code}
    lines += ['', f'Wrote {run["harvest"]} with {len(rows)} rows.', '',
              '| Status | County | Office | Phone | Address | Note |', '|---|---|---|---|---|---|']
    counts = {}
    for r in rows:
        s = status.get((r['county'] or '', r['phone'] or '', r['name']), '')
        counts[s or 'unmatched'] = counts.get(s or 'unmatched', 0) + 1
        lines.append('| ' + ' | '.join(str(v or '').replace('|', '/') for v in
                                       (s, r['county'], r['name'], r['phone'], r['address'], r['note'])) + ' |')
    run['statuses'] = counts
    report(lines)
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('state', nargs='?')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    cfg = c.read(CONFIG)
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    ledger = read_ledger()
    def done(code):  # a state runs once per "pass" set in its settings
        want = cfg['states'].get(code, {}).get('pass', 1)
        return any(r['state'] == code and r.get('pass', 1) >= want and r.get('status') != 'error'
                   for r in ledger['runs'])
    queue = [args.state.upper()] if args.state else [q for q in cfg['queue'] if not done(q)]
    output(states=' '.join(queue))
    errors, started = 0, datetime.datetime.now()
    for code in queue:
        total = spent(ledger)
        if today >= cfg['stop_on']:
            report([f"Stopped before {code}: the credit's last day is past ({cfg['stop_on']})."])
            break
        minutes = (datetime.datetime.now() - started).total_seconds() / 60
        if minutes > cfg['max_minutes']:
            report([f"Stopped before {code}: this run has taken {minutes:.0f} minutes; the next push picks it up."])
            break
        if total + cfg['state_reserve_usd'] > cfg['budget_usd']:
            report([f"Stopped before {code}: ${total:.2f} spent of the ${cfg['budget_usd']:.2f} budget, and a state "
                    f"can cost up to ${cfg['state_reserve_usd']:.2f}."])
            break
        run = {'state': code, 'date': today, 'pass': cfg['states'].get(code, {}).get('pass', 1), 'calls': 0,
               'searches': 0, 'cost_usd': 0.0}
        try:
            run_state(code, cfg, today, run, args.dry_run)
        except Exception as e:  # noqa: BLE001 - record what was spent, then go on or stop
            run.update(status='error', error=f'{type(e).__name__}: {str(e)[:300]}')
            report([f'{code} stopped with an error: {run["error"]}'])
            errors += 1
        else:
            errors = 0
        if args.dry_run:
            continue
        ledger['runs'].append(run)
        c.write_json(LEDGER, ledger)
        print(f"{code}: {run['status']}, ${run['cost_usd']:.3f}; ledger total ${spent(ledger):.2f}")
        if errors >= 2:
            report(['Stopped: two states in a row ended with an error.'])
            break
    report([f"Spend ledger total: ${spent(ledger):.2f} of the ${cfg['budget_usd']:.2f} budget."])


if __name__ == '__main__':
    main()
