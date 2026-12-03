"""Mobility Talk: draft country listings from official pages, with Claude finding and reading them.

    python3 scripts/mining/mobility_world_with_claude.py CA:work            # one country and section
    python3 scripts/mining/mobility_world_with_claude.py                    # every entry in "queue" not yet run
    python3 scripts/mining/mobility_world_with_claude.py CA:work --dry-run  # no Claude call and no cost

Mobility Talk (travisvought-byte/mobility) lists, for each country, where disabled people start, the disability payment,
equipment and getting around, job help, and rights bodies. Its docs/DATA-PIPELINE.md takes research from "a person or
an AI agent with read-only web access" as a JSON list of rows, which its scripts/mining/stage.py checks for duplicates
and its promote.py publishes. This script writes those rows. It runs here because the Claude Console keys, their caps
and the shared spend ledger (data/mining/claude-harvest-spend.json, job "mobility") live in this repository. Settings
are in data/mining/claude-mobility-world.json; a checkout of the mobility repository is read for the countries, what
each already lists and the section names.

1. Claude's web search names the official page of the agency or national body (a government ministry or agency, the
   national disability council, the national human rights institution, the national federation of disabled people's
   organizations). Those are leads only: social media, news, encyclopedias and directories are never read.
2. The script reads each page itself, once. A page that fails to load, refuses the request or shows a bot check is
   skipped and noted, never worked around.
3. Claude lists the service the page shows. The script keeps a row only when the page prints the service's or the
   organization's name as Claude copied it, keeps the phone only when the page prints it, and cites the page read.
   Phones in international format are left for stage.py to drop, as the site prints numbers dialed inside the country.

The rows land on a branch for a person to stage, look over and promote in the mobility repository.
"""
import argparse
import datetime
import json
import re
import sys
import unicodedata
import urllib.parse
from pathlib import Path

import claude_accounts as accounts
import common as c
import harvest_with_claude as hwc

CONFIG = c.MINING / 'claude-mobility-world.json'
OUT_DIR = c.MINING / 'mobility-research'
NOT_OWN_PAGES = ('facebook.', 'twitter.', 'x.com', 'instagram.', 'linkedin.', 'youtube.', 'tiktok.', 'reddit.',
                 'wikipedia.', 'wikiwand.', 'medium.com', 'scribd.', 'issuu.', 'yelp.', 'tripadvisor.', 'quora.')
NULLABLE = {'type': ['string', 'null']}
ROWS_SCHEMA = {
    'type': 'object',
    'properties': {'resources': {'type': 'array', 'items': {
        'type': 'object',
        'properties': {
            'page': {'type': 'integer'},
            'name': {'type': 'string'}, 'name_as_printed': {'type': 'string'},
            'org': {'type': 'string'}, 'org_as_printed': {'type': 'string'},
            'what': {'type': 'string'}, 'how': {'type': 'string'},
            'phone': NULLABLE, 'how_given': {'type': 'boolean'},
        },
        'required': ['page', 'name', 'name_as_printed', 'org', 'org_as_printed', 'what', 'how', 'phone', 'how_given'],
        'additionalProperties': False,
    }}},
    'required': ['resources'],
    'additionalProperties': False,
}


def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s or '')).strip().casefold()


def shows(text, value):
    """The page prints value: every word of it (Latin script), or the whole of it (any script)."""
    return bool(norm(value)) and (hwc.printed(text, value) or norm(value) in norm(text))


def phone_printed(text, phone):
    """The page prints these digits as one number (any spacing or punctuation between them)."""
    d = re.sub(r'\D', '', phone or '')
    if not 3 <= len(d) <= 15:
        return False
    return bool(re.search(r'(?<!\d)' + r'[\s.()\-/]{0,2}'.join(d) + r'(?!\d)', text))


def clean_url(url):
    """The page's address without a session id, a tracking tag or a fragment, so a citation works for anyone."""
    url = re.sub(r';jsessionid=[^?#]*', '', url, flags=re.I)
    parts = urllib.parse.urlsplit(url)
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
             if not re.fullmatch(r'(?i).*sess.*|sid|token|trk|utm_.*|fbclid|gclid|ref', k)]
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), ''))


def own_page(url):
    """An organization's own page, and not a US government or .us site: Mobility Talk's country pages are outside the
    US, and a US state's agency can share a country's name (Georgia)."""
    host = hwc.site(url)
    return (url.startswith(('http://', 'https://')) and not any(b in host for b in NOT_OWN_PAGES)
            and not host.endswith(('.gov', '.us', '.mil')))


def mobility(cfg):
    root = Path(cfg.get('mobility_dir', 'mobility'))
    if not root.is_absolute():
        root = c.ROOT / root
    world = json.loads((root / 'data/world.json').read_text())
    registry = json.loads((root / 'pipeline/registry.json').read_text())
    families = {f['section']: f for f in registry['families'] if f.get('applies_to') == 'country'}
    return world, families


def search_prompt(country, family, tried=()):
    system = ('You find official web pages for Mobility Talk, a free public guide for disabled people and their '
              'families. Name only a page on the website of the government agency or national body that runs the '
              'service: a ministry or agency, the national disability council or one-stop service, the national human '
              'rights institution, or the national federation of disabled people\'s organizations. Never a social '
              'media page, a news story, an encyclopedia, a directory or a page that only links elsewhere.')
    hint = next((s.get('note') for s in family.get('sources', []) if s.get('note')), '')
    user = f"""Find the official page in {country['name']} for: {family['label']}. {hint}
The page should say what the service is and how a person reaches or applies for it, ideally with a public phone number.
Search one query at a time, in English and in the country's own language. Give at most 4 pages, the best first.

End your reply with one JSON object and nothing after it:
{{"pages": [{{"url": "<page address>", "org": "<who runs it>"}}]}}
Give each address exactly as the search returned it."""
    if tried:
        user += ('\n\nAn earlier search already tried these pages, and they either failed to load or showed no such '
                 'service. Name different pages, on the same body\'s website or another official one:\n'
                 + '\n'.join(f'- {u}' for u in tried))
    return system, user


def tried_before(code, section, today):
    """Every page an earlier pass of this job read for this country and section."""
    urls = []
    for path in sorted(OUT_DIR.glob(f'{code.lower()}-{section}-*.json')):
        if today in path.name:
            continue
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        urls += [p['url'] for p in data.get('pages', []) if p.get('url') and p['url'] not in urls]
    return urls


def read_prompt(country, family, pages):
    system = ('You read official web pages for Mobility Talk, a free public guide for disabled people. You state only '
              'what the page says and never add anything from outside it.')
    body = '\n\n'.join(f'=== PAGE {i}: {p["url"]} ===\n{p["text"]}' for i, p in enumerate(pages, 1))
    user = f"""Below is the text of {len(pages)} pages, each headed by its number and address.

List the service in {country['name']} that these pages show for: {family['label']}. Give at most two, the most useful first. Only a service for disabled people themselves (not one only for employers or for claims already made) that a person anywhere in {country['name']} can use or contact, and that the page gives a way to reach or apply for. If no page shows one, return an empty list. For each:
- page: the number of the page that describes it.
- name: the service's name in plain English (the page's own English name if it has one).
- name_as_printed: the service's name exactly as the page prints it, in the page's language.
- org: the organization that runs it, in plain English.
- org_as_printed: that organization's name exactly as the page prints it.
- what: one or two plain English sentences on what it offers, only what the page states.
- how: one plain English sentence on how a person reaches or applies for it nationwide, only what the page states. Never a route meant for one region only or for employers.
- how_given: true only if the page itself gives a way for a person to reach or apply for it (a phone, an email, an
  office, an online form or portal); false if you had to say the page gives none.
- phone: its national public phone exactly as the page prints it, as dialed inside {country['name']} (no country code), or null. Never a regional line, a fax or a personal number.

{body}"""
    return system, [{'role': 'user', 'content': user}]


def to_row(item, pages, code, family, today):
    """A research row for Mobility Talk's stage.py, or (None, why) when the page does not bear it out."""
    page = hwc.page_of(item, pages)
    if not page:
        return None, 'no page given'
    text = page['text']
    if not (shows(text, item.get('name_as_printed')) or shows(text, item.get('org_as_printed'))):
        return None, 'the page does not print the name or organization Claude gave'
    if not (item.get('what') or '').strip() or not (item.get('how') or '').strip():
        return None, 'no description or how-to-reach line'
    if item.get('how_given') is False:
        return None, 'the page gives no way to reach or apply for it'
    phone = (item.get('phone') or '').strip()
    checked = 'the name'
    if phone and phone_printed(text, phone):
        checked += ' and phone'
    else:
        phone = ''
    url = clean_url(page['url'])
    return {
        'place': code, 'family': family['id'], 'section': family['section'],
        'name': hwc.no_email(item['name']).strip(), 'org': hwc.no_email(item['org']).strip(),
        'what': item['what'].strip(), 'how': item['how'].strip(), 'phone': phone, 'url': url, 'sources': [url],
        'reviewed_on': today, 'record_status': 'official_source_reviewed',
        'evidence_note': f'Read in full on {hwc.site(url)} by the Claude mobility job; {checked} checked against '
                         f'the page text.',
    }, None


def run_item(item, cfg, world, families, today, run, dry_run=False):
    code, _, section = item.partition(':')
    country = next((x for x in world['countries'] if x['code'] == code), None)
    family = families.get(section)
    lines = [f"## Claude mobility: {country['name'] if country else code}, {section} ({today})", '']
    if not country or not family:
        run['status'] = 'not configured'
        hwc.report(lines + ['Not a country on the site or not a country section.'])
        return run
    if any(r.get('section') == section for r in country.get('resources', [])):
        run['status'] = 'already listed'
        hwc.report(lines + ['Passed over: the site already lists this section for this country.'])
        return run
    if dry_run:
        run['status'] = 'dry_run'
        return run
    client = accounts.client()
    d = cfg['discover']
    tools = [{'type': d['tool'], 'name': 'web_search', 'max_uses': d['max_searches']}]
    tried = tried_before(code, section, today) if cfg.get('pass', 1) > 1 else []
    system, user = search_prompt(country, family, tried)
    text, use = hwc.search(cfg, client, tools, system, user, run, d['max_cost_usd'])
    wanted, not_taken = [], []
    for lead in hwc.reply_list(text, 'pages'):
        url = str(lead.get('url') or '').strip() if isinstance(lead, dict) else ''
        if not url or url in [w['url'] for w in wanted]:
            continue
        if url in tried:
            not_taken.append({'url': url, 'why': 'read by an earlier pass'})
            continue
        if not own_page(url):
            not_taken.append({'url': url, 'why': 'not an organization\'s own page'})
        elif len(wanted) < cfg['max_pages']:
            wanted.append({'url': url, 'found_by': 'search'})
    pages = hwc.read_pages(wanted, cfg['max_chars_per_page'])
    hwc.page_table(pages, not_taken, lines, run)
    if use['stopped']:
        lines.append(f"Search: {use['stopped']}.")
    ok = [p for p in pages if p['ok']]
    rows, held, stopped = [], [], None
    for group in hwc.batches(ok, cfg['batch_chars']):
        system, messages = read_prompt(country, family, group)
        found, usage = hwc.call_claude(cfg, system, messages, schema=ROWS_SCHEMA, key='resources')
        run.update(calls=run['calls'] + 1, cost_usd=round(run['cost_usd'] + usage['cost_usd'], 4))
        if found is None:
            stopped = usage['stopped']
            lines.append(f'A reading call stopped: {stopped}.')
            continue
        for x in found:
            row, why = to_row(x, group, code, family, today)
            if row and not any(r['name'] == row['name'] for r in rows):
                rows.append(row)
            elif not row:
                page = hwc.page_of(x, group)
                held.append({'name': x.get('name'), 'url': page['url'] if page else None, 'why': why})
    rows = rows[:2]
    lines += ['', '| Kept | Name | Page |', '|---|---|---|']
    lines += [f"| yes | {r['name']} | {r['url']} |" for r in rows]
    lines += [f"| no: {h['why']} | {h['name']} | {h['url'] or ''} |" for h in held]
    lines.append(f"Model {cfg['model']}: {run['calls']} call(s), {run['searches']} search(es), "
                 f"${run['cost_usd']:.3f} for this section.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    suffix = f"-p{cfg['pass']}" if cfg.get('pass', 1) > 1 else ''
    path = OUT_DIR / f'{code.lower()}-{section}-{today}{suffix}.json'
    c.write_json(path, {
        'place': code, 'section': section, 'retrieved_on': today,
        'read_by': f"scripts/mining/mobility_world_with_claude.py with {cfg['model']}",
        'how_read': "Claude's web search named official pages; the script read each page itself and skipped any that "
                    'failed, refused or showed a bot check. Claude listed the service from the page text, and the '
                    'script kept a row only when the page prints its name, and the phone only when the page prints '
                    'it. Stage and promote in the mobility repository after a person looks it over.',
        'pages': [{k: p[k] for k in ('url', 'ok', 'why', 'kind', 'chars', 'cut') if k in p} for p in pages],
        'leads_not_taken': not_taken, 'held': held, 'rows': rows,
    })
    run.update(harvest=path.relative_to(c.ROOT).as_posix(), rows=len(rows), held=len(held),
               status='stopped' if stopped and not rows else 'harvested')
    hwc.report(lines)
    return run


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('item', nargs='?', help='a country code and section, such as CA:work')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    cfg = json.loads(CONFIG.read_text())
    world, families = mobility(cfg)
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    ledger = hwc.read_ledger()

    def done(item):
        code, _, section = item.partition(':')
        return any(r.get('job') == 'mobility' and r['state'] == code and r.get('topic') == section
                   and r.get('pass', 1) >= cfg.get('pass', 1) and r.get('status') != 'error' for r in ledger['runs'])
    queue = [args.item] if args.item else [q for q in cfg['queue'] if not done(q)]
    queue = [q.partition(':')[0].upper() + ':' + q.partition(':')[2].lower() for q in queue]
    errors, started, empty, retried = 0, datetime.datetime.now(), set(), set()
    first_new = len(ledger['runs'])
    while queue:
        item = queue.pop(0)
        minutes = (datetime.datetime.now() - started).total_seconds() / 60
        if minutes > cfg['max_minutes']:
            hwc.report([f'Stopped before {item}: this run has taken {minutes:.0f} minutes; the next push picks it up.'])
            break
        acct, why = accounts.pick(ledger, today, cfg['item_reserve_usd'], empty)
        if not acct and not args.dry_run:
            hwc.report([f"Stopped before {item}: no key has room ({'; '.join(why)})."])
            break
        code, _, section = item.partition(':')
        run = {'job': 'mobility', 'state': code, 'topic': section, 'date': today, 'calls': 0, 'searches': 0,
               'cost_usd': 0.0, 'pass': cfg.get('pass', 1), 'key': acct['secret'] if acct else accounts.DEFAULT_KEY}
        try:
            run_item(item, cfg, world, families, today, run, args.dry_run)
        except Exception as e:  # noqa: BLE001 - record what was spent, then go on or stop
            run.update(status='error', error=f'{type(e).__name__}: {str(e)[:300]}')
            if accounts.out_of_credit(e) and item not in retried:
                empty.add(run['key'])
                retried.add(item)
                queue.insert(0, item)
                hwc.report([f"{item}: the {run['key']} credit ran out; moving to the next key."])
            else:
                hwc.report([f'{item} stopped with an error: {run["error"]}'])
                errors += 1
        else:
            errors = 0
        if args.dry_run:
            print(item, run.get('status'))
            continue
        ledger['runs'].append(run)
        c.write_json(hwc.LEDGER, ledger)
        print(f"{item}: {run.get('status')}, ${run['cost_usd']:.3f} on {run['key']}; ledger total "
              f"${accounts.spent(ledger):.2f}")
        if errors >= 2:
            hwc.report(['Stopped: two sections in a row ended with an error.'])
            break
    new = [r for r in ledger['runs'][first_new:] if r.get('job') == 'mobility']
    hwc.report([f"Rows drafted: {sum(r.get('rows') or 0 for r in new)} in {len(new)} section(s), "
                f"${sum(r['cost_usd'] for r in new):.2f}. Spend ledger by key: {accounts.summary(ledger)}."])


if __name__ == '__main__':
    sys.exit(main())
