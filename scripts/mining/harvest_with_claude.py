"""Draft a harvest file from one state's official veterans-office pages, with Claude listing the offices.

    python3 scripts/mining/harvest_with_claude.py AZ            # read the pages, one Claude call, write the harvest
    python3 scripts/mining/harvest_with_claude.py AZ --dry-run  # read and size the pages only: no Claude call, no cost
    python3 scripts/mining/harvest_with_claude.py               # the state named in "queue"

The pages for each state, the model and the per-run spend cap are in data/mining/claude-harvest.json. The script reads
those pages itself. A page that fails to load, refuses the request or shows a bot check is skipped and noted, never
worked around. It sends the text of the pages that loaded to Claude in one Messages API call, on the ANTHROPIC_API_KEY
key, and refuses to make the call when the most it could cost is over the cap. It then checks every phone, address and
hours value Claude returns against the page text: a value it cannot find is left out, fax and cell lines are dropped,
and a row with no phone, or whose county the page does not name, is `uncertain`. Claude is told to leave out personal
names, and the script drops any email. The harvest is a draft for a person; candidates.py and the review decide what is
published.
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
    if urllib.parse.urlsplit(final).hostname != urllib.parse.urlsplit(url).hostname:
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


def call_claude(cfg, system, messages):
    import anthropic
    client = anthropic.Anthropic()
    model, max_out = cfg['model'], cfg['max_output_tokens']
    price = cfg['price_per_mtok']
    counted = client.messages.count_tokens(model=model, system=system, messages=messages).input_tokens
    ceiling = counted * price['input'] / 1e6 + max_out * price['output'] / 1e6
    if ceiling > cfg['max_cost_usd']:
        return None, {'input_tokens': counted, 'ceiling_usd': round(ceiling, 4),
                      'stopped': f'the most this call could cost (${ceiling:.2f}) is over the ${cfg["max_cost_usd"]:.2f} cap'}
    request = dict(model=model, max_tokens=max_out, system=system, messages=messages,
                   output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA}})
    try:
        resp = client.messages.create(thinking={'type': 'between_tools'}, **request)
    except anthropic.BadRequestError as e:
        if 'thinking' not in str(e):
            raise
        resp = client.messages.create(**request)
    usage = {'input_tokens': resp.usage.input_tokens, 'output_tokens': resp.usage.output_tokens,
             'ceiling_usd': round(ceiling, 4)}
    usage['cost_usd'] = round(usage['input_tokens'] * price['input'] / 1e6
                              + usage['output_tokens'] * price['output'] / 1e6, 4)
    if resp.stop_reason != 'end_turn':
        usage['stopped'] = f'Claude stopped early ({resp.stop_reason})'
        return None, usage
    text = next(b.text for b in resp.content if b.type == 'text')
    return json.loads(text)['offices'], usage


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('state', nargs='?')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    cfg = c.read(CONFIG)
    code = (args.state or cfg['queue']).upper()
    if code not in cfg['states']:
        sys.exit(f'{code} has no pages in {CONFIG.name}')
    entry = next((s for s in c.registry() if s['code'] == code), None)
    if not entry:
        sys.exit(f'{code} is not in states/registry.json')
    state_cfg = cfg['states'][code]
    offices_file = c.ROOT / entry['offices']
    published = c.read(offices_file)
    published = published if isinstance(published, list) else published.get('offices', [])
    counties = sorted({o['county'] for o in published if o.get('county')})
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()

    pages = [fetch(url, cfg['max_chars_per_page']) for url in state_cfg['pages']]
    read = [p for p in pages if p['ok']]
    lines = [f'## Claude harvest: {entry["name"]} ({today})', '', '| Page | Read |', '|---|---|']
    for p in pages:
        status = (f"yes, {p['kind']}, {p['chars']:,} characters" + (', cut to the cap' if p['cut'] else '')
                  if p['ok'] else f"skipped: {p['why']}")
        lines.append(f"| {p['url']} | {status} |")
    lines.append('')
    output(state=code)
    if not read:
        # A site that refuses the runner is a skip under the evidence rules, not a failure of the job.
        report(lines + ['No page could be read, so Claude was not called and nothing was written.'])
        print(f'::warning::No {code} page could be read; nothing was spent or written.')
        return
    system, messages = prompt(entry['name'], counties, read)
    if args.dry_run:
        chars = len(system) + len(messages[0]['content'])
        report(lines + [f'Dry run: about {chars // 3:,} input tokens; Claude was not called.'])
        return
    offices, usage = call_claude(cfg, system, messages)
    lines.append(f"Model {cfg['model']}: {usage['input_tokens']:,} tokens in"
                 + (f", {usage['output_tokens']:,} out, ${usage['cost_usd']:.3f} (cap ${cfg['max_cost_usd']:.2f})"
                    if 'cost_usd' in usage else ''))
    if offices is None:
        report(lines + ['', f"Stopped: {usage['stopped']}. Nothing was written."])
        sys.exit(1)

    rows = [to_row(o, read, code, state_cfg['agency'], counties) for o in offices]
    skipped = [p for p in pages if not p['ok']]
    harvest = {
        'source_id': SOURCE_ID,
        'source_url': read[0]['url'],
        'source_title': f"{state_cfg['agency']}: veterans office pages",
        'linked_from': state_cfg.get('linked_from'),
        'retrieved_on': today,
        'review_method': REVIEW_METHOD,
        'read_by': f"scripts/mining/harvest_with_claude.py with {cfg['model']}",
        'how_read': (
            f"The job fetched each page listed under pages on {today} and took its text"
            + (' (PDF text extracted)' if any(p['kind'] == 'pdf' for p in read) else '')
            + (f" (long pages cut at {cfg['max_chars_per_page']:,} characters)" if any(p['cut'] for p in read) else '')
            + '. '
            + f"Claude ({cfg['model']}) listed the offices from that text in one call. The script then checked every "
            'phone, address and hours value against the page text: a value it could not find is left out, fax and '
            'cell lines are dropped, and a row with no phone, or whose county the page does not name, is uncertain. '
            'Claude was told to leave out personal names, emails, cell and fax numbers, and the script drops any '
            'email. '
            + (f"Skipped, not read: {'; '.join(p['url'] + ' (' + p['why'] + ')' for p in skipped)}. " if skipped else '')
            + 'A person checks every row before anything is published.'),
        'pages': [{k: p[k] for k in ('url', 'ok', 'why', 'kind', 'chars', 'cut') if k in p} for p in pages],
        'rows': rows,
    }
    path = c.MINING / 'harvest' / f'{SOURCE_ID}-{code.lower()}-{today}.json'
    c.write_json(path, harvest)
    output(harvest=path.relative_to(c.ROOT).as_posix())

    import candidates
    status = {(r['county'], r['phone'], r['name']): r['status'] for r in candidates.rows()
              if r['source_id'] == SOURCE_ID and r['retrieved_on'] == today and r['state'] == code}
    lines += ['', f'Wrote {path.relative_to(c.ROOT).as_posix()} with {len(rows)} rows.', '',
              '| Status | County | Office | Phone | Address | Note |', '|---|---|---|---|---|---|']
    for r in rows:
        s = status.get((r['county'] or '', r['phone'] or '', r['name']), '')
        lines.append('| ' + ' | '.join(str(v or '').replace('|', '/') for v in
                                       (s, r['county'], r['name'], r['phone'], r['address'], r['note'])) + ' |')
    report(lines)


if __name__ == '__main__':
    main()
