"""Checks for the resource-mining pipeline (docs/MINING.md). Runs offline."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'mining'))
import common as c  # noqa: E402

STATUSES = {'active', 'benchmark', 'manual', 'to_verify', 'needs_owner', 'rejected'}
CATEGORIES = {'veterans_office', 'aging_agency', 'ombudsman', 'independent_living', 'legal_aid', 'housing',
              'va_facilities', 'care_facilities', 'claims_help', 'emergency_numbers', 'crisis_line', 'program'}
ROW_KEYS = {'state', 'county', 'category', 'name', 'organization', 'phone', 'other_phones', 'address', 'hours',
            'confidence', 'note'}
problems = []


def need(ok, message):
    if not ok:
        problems.append(message)


# Helpers
need(c.digits('(501) 683-2382') == '5016832382', 'digits strips punctuation')
need(c.digits('1-800-952-9243') == '8009529243', 'digits strips a leading 1')
need(c.url_key('https://www.Example.org/a/') == 'example.org/a', 'url_key normalizes')
need(c.level_of('full_official_page_text') == 'B' and c.level_of('official_search_excerpt') == 'C', 'levels')
need(c.level_of('anything', confirmed=True) == 'A' and c.level_of(None) == 'D', 'level fallbacks')
need(c.add_days('2026-11-23', 90) == '2027-02-21', 'add_days')

# Source registry
reg = c.read(c.MINING / 'sources.json')
ids = [s['id'] for s in reg['sources']]
need(len(ids) == len(set(ids)), 'source ids are unique')
for s in reg['sources']:
    for key in ('id', 'name', 'publisher', 'scope', 'category', 'url', 'access', 'fetch', 'yields', 'evidence_level',
                'cadence_days', 'status', 'last_checked', 'notes'):
        need(key in s, f"{s.get('id')}: has {key}")
    need(s.get('status') in STATUSES, f"{s['id']}: status {s.get('status')} is known")
    need(s.get('category') in CATEGORIES, f"{s['id']}: category {s.get('category')} is known")
    need(s.get('evidence_level') in c.LEVELS, f"{s['id']}: evidence level")
    need(s.get('url') is None or s['url'].startswith('https://'), f"{s['id']}: https url")
    if s.get('fetch'):
        need(s['fetch'].get('url', '').startswith('https://'), f"{s['id']}: fetch url is https")
        keyed = s['access'] == 'api_key_required'
        need(s['access'] == 'open_dataset' or (keyed and s['fetch'].get('key_env')),
             f"{s['id']}: only open datasets, or a keyed API whose key comes from the environment, are fetched")

# Harvest files
for path in sorted((c.MINING / 'harvest').glob('*.json')):
    h = c.read(path)
    for key in ('source_id', 'source_url', 'source_title', 'retrieved_on', 'review_method', 'how_read', 'rows'):
        need(key in h, f'{path.name}: has {key}')
    need(h.get('source_id') in ids, f'{path.name}: source {h.get("source_id")} is in the registry')
    need(path.name.startswith(h.get('source_id', '?')) and h.get('retrieved_on', '?') in path.name,
         f'{path.name}: named <source id>-<retrieved_on>.json')
    need(h.get('source_url', '').startswith('https://'), f'{path.name}: https source')
    need(h.get('review_method') in c.METHOD_LEVEL, f'{path.name}: review method is on the evidence ladder')
    for i, row in enumerate(h.get('rows', [])):
        missing = ROW_KEYS - set(row)
        need(not missing, f'{path.name} row {i}: missing {sorted(missing)}')
        need(row.get('category') in CATEGORIES, f'{path.name} row {i}: category')
        need(row.get('confidence') in ('clear', 'uncertain'), f'{path.name} row {i}: confidence')
        need(row.get('phone') or row.get('confidence') == 'uncertain', f'{path.name} row {i}: no phone means uncertain')
        need(row.get('confidence') == 'clear' or row.get('note'), f'{path.name} row {i}: an uncertain row says why')
        if row.get('phone'):
            need(len(c.digits(row['phone'])) == 10, f'{path.name} row {i}: ten-digit phone')

# The report builders run on the current published data. Their committed outputs are snapshots refreshed by the
# monthly workflow and with each harvest, so other changes to state data never fail this check.
import candidates  # noqa: E402
import coverage  # noqa: E402
import ledger  # noqa: E402

report = coverage.build()
need(len(report['states']) == len(c.registry()), 'coverage has every registered state')
need([r['thinness_rank'] for r in report['states']] == list(range(1, len(report['states']) + 1)), 'ranks are 1..n')
need(all(0 <= r['local_or_regional_reach'] <= 1 for r in report['states']), 'reach is a share')
book = ledger.build()
need(book['sources'] and all(s['url'] for s in book['sources']), 'ledger lists sources')
table = candidates.rows()
need(len({r['candidate_id'] for r in table}) == len(table), 'candidate ids are unique')
need({r['status'] for r in table} <= {'new', 'already_published', 'phone_conflict', 'uncertain', 'duplicate'},
     'candidate statuses are known')

# The keyed VA fetcher: skipped cleanly with no key, and with a stub in place of the network it pages through each
# state, falls back to the other host when the configured one refuses the key, and never puts the key in a URL.
import io  # noqa: E402
import json as _json  # noqa: E402
import os  # noqa: E402
import urllib.error  # noqa: E402
import fetch_open_data as fod  # noqa: E402

va_rule = next(s['fetch'] for s in reg['sources'] if s['id'] == 'va-facilities-api')
saved_key = os.environ.pop(va_rule['key_env'], None)
try:
    fod.fetch_va_facilities_api(va_rule, getter=lambda *a, **k: b'{}', pause=0)
    need(False, 'VA fetcher without a key is skipped')
except fod.Skipped:
    pass
os.environ[va_rule['key_env']] = 'test-key-not-real'
seen = []


def stub(url, headers=None):
    seen.append(url)
    need(headers == {'apikey': 'test-key-not-real'} and 'test-key-not-real' not in url, 'key only in the header')
    if url.startswith(va_rule['url']):  # the configured host refuses the key in this stub
        raise urllib.error.HTTPError(url, 401, 'refused', {}, io.BytesIO(b''))
    page = int(url.rsplit('page=', 1)[1])
    item = {'id': f'vha_{page}', 'attributes': {'name': 'Clinic', 'facilityType': 'va_health_facility',
                                                'address': {'physical': {'city': 'Little Rock', 'state': 'AR'}},
                                                'phone': {'main': '501-257-1000'}}}
    return _json.dumps({'data': [item], 'meta': {'pagination': {'totalPages': 2}}}).encode()


try:
    _, va_rows, va_base = fod.fetch_va_facilities_api(va_rule, getter=stub, pause=0)
finally:
    os.environ.pop(va_rule['key_env'], None)
    if saved_key is not None:
        os.environ[va_rule['key_env']] = saved_key
need(va_base == va_rule['fallback_url'], 'VA fetcher falls back to the other host once')
need(len(va_rows) == 2 * len(fod.VA_STATES), 'VA fetcher reads every page of every state')
need(va_rows[0]['phone'] == '501-257-1000' and va_rows[0]['city'] == 'Little Rock', 'VA rows are slimmed')
need(sum(u.startswith(va_rule['url']) for u in seen) == 1, 'the refused host is tried once, not per state')
need(fod.va_environment(va_rule['url']) == 'sandbox' and fod.va_environment(va_rule['fallback_url']) == 'production',
     'VA environment is recorded')
os.environ[va_rule['base_env']] = 'https://example.invalid/override'
need(fod.va_hosts(va_rule)[0] == 'https://example.invalid/override', 'VA_FACILITIES_API_BASE overrides the host')
os.environ.pop(va_rule['base_env'], None)
need(fod.va_hosts(va_rule)[0] == va_rule['url'], 'the registry url is the default host')

# Published VA locations (data/public/va-facilities/<st>.json, from scripts/mining/va_listings.py).
for path in sorted((c.ROOT / 'data' / 'public' / 'va-facilities').glob('*.json')):
    va = c.read(path)
    need(path.stem == va['state'].lower(), f'{path.name}: named for its state')
    need(va['source']['id'] == 'va-facilities-api' and va['source']['retrieved_on'], f'{path.name}: source and date')
    need(len({r['id'] for r in va['rows']}) == len(va['rows']), f'{path.name}: facility ids are unique')
    for r in va['rows']:
        need(r['state'] == va['state'], f'{path.name} {r["id"]}: in its state')
        main = re.split(r'\s*(?:x|ext|/)', r['phone'], flags=re.I)[0]
        need(len(c.digits(main)) == 10, f'{path.name} {r["id"]}: ten-digit phone, extension allowed')
        need(r['kind'] in ('health', 'vet_center', 'benefits', 'cemetery'), f'{path.name} {r["id"]}: kind')
        need(r['source_url'].startswith('https://') and r['retrieved_on'], f'{path.name} {r["id"]}: cited')
        need('closed' not in (r.get('notice') or '').lower(), f'{path.name} {r["id"]}: no closed facility')
    need((c.ROOT / 'va-locations' / path.stem / 'index.html').is_file(), f'{path.name}: its page is built')

# The Claude harvest job (scripts/mining/harvest_with_claude.py): its config and its offline checks of Claude's rows.
import harvest_with_claude as hwc  # noqa: E402

hc = c.read(hwc.CONFIG)
need(hc['queue'] and all(q in hc['states'] for q in hc['queue']), 'Claude harvest queue names configured states')
need(0 < hc['max_cost_usd'] <= 1 and 0 < hc['discover']['max_cost_usd'] <= 2, 'Claude harvest per-call caps are small')
need(hc['state_reserve_usd'] >= hc['discover']['max_cost_usd'], 'Claude harvest: each state reserves its search cap')
need(hwc.SOURCE_ID in ids and hwc.REVIEW_METHOD in c.METHOD_LEVEL, 'Claude harvest source and method are registered')
for code, sc in hc['states'].items():
    need(any(s['code'] == code for s in c.registry()), f'Claude harvest {code}: a registered state')
    need(sc.get('skip') or sc.get('discover') or sc['pages'], f'Claude harvest {code}: pages to read or a search')
    need(all(u.startswith('https://') for u in sc['pages']), f'Claude harvest {code}: https pages')
for name, t in hc.get('topics', {}).items():
    src = next((x for x in reg['sources'] if x['id'] == t['source_id']), {})
    need(src.get('category') == name, f'Claude harvest topic {name}: its source is registered under that category')
    need(t['review_method'] in c.METHOD_LEVEL, f'Claude harvest topic {name}: review method on the evidence ladder')
    need(all(u.startswith('https://') for u in t.get('pages', [])), f'Claude harvest topic {name}: https pages')
    need(t.get('pages') or t.get('discover'), f'Claude harvest topic {name}: pages to read or a search')
    need(all(u.startswith('https://') and code in {x['code'] for x in c.registry()}
             for code, us in t.get('state_pages', {}).items() for u in us),
         f'Claude harvest topic {name}: state pages are https and name registered states')
for item in hc.get('topic_queue', []):
    code, _, name = item.partition(':')
    need(any(s['code'] == code for s in c.registry()) and name in hc.get('topics', {}),
         f'Claude harvest topic queue {item}: a registered state and a configured topic')
ledger = c.read(hwc.LEDGER)
# The Console keys the Claude jobs bill to (scripts/mining/claude_accounts.py).
import claude_accounts  # noqa: E402

accts = claude_accounts.accounts()
need(accts and len({a['secret'] for a in accts}) == len(accts) and accts[0]['secret'] == claude_accounts.DEFAULT_KEY,
     'Claude accounts: distinct secrets, the original key first')
for a in accts:
    need(0 < a['budget_usd'] < a['credit_usd'] and a['stop_on'] <= '2026-12-15',
         f"Claude account {a['secret']}: budget under its credit and a stop date by the credit's end")
    need(claude_accounts.spent(ledger, a['secret']) <= a['budget_usd'], f"Claude account {a['secret']}: spend within budget")
    need(re.fullmatch(r'wrkspc_[A-Za-z0-9]+', a.get('workspace_id', 'wrkspc_x')),
         f"Claude account {a['secret']}: a workspace_id, where set, is a Console workspace ID")
need({claude_accounts.key_of(r) for r in ledger['runs']} <= {a['secret'] for a in accts},
     'Claude spend ledger: every run names a configured key')
need(claude_accounts.out_of_credit('Your credit balance is too low to access the Anthropic API.')
     and not claude_accounts.out_of_credit('overloaded'), 'a used-up credit is recognised')
need(hwc.parse_topic_leads('Here.\n{"pages": [{"url": "https://a.gov/x", "covers": "all"}, {"url": "https://a.gov/x"}, '
                           '{"covers": "none"}]}') == ['https://a.gov/x'], 'topic search leads are page addresses, once')
need(hwc.aggregator('https://www.facebook.com/legalaid') and not hwc.aggregator('https://www.legalaidwv.org/apply'),
     'topic search never reads a social or directory company page as a program site')
omb = ('Region 4 Ombudsman\nServing Adams, Brown and Clay counties\nCall 614-555-0142\nFax 614-555-0143\n'
       'Statewide office 800-555-0100')
prow = hwc.to_topic_row({'page': 1, 'name': 'Region 4 Ombudsman', 'organization': None, 'own_site': False,
                         'phone': '614-555-0143', 'other_phones': ['614-555-0142'], 'address': None, 'hours': None,
                         'statewide': False, 'counties': ['Adams County', 'Brown', 'Clay', 'Gotham'],
                         'area_printed': None, 'note': None},
                        [{'url': 'https://aging.example.gov/omb', 'text': omb}], 'OH', 'ombudsman',
                        ['Adams', 'Brown', 'Clay', 'Dark'])
need(prow['phone'] == '614-555-0142' and prow['service_area'] == ['Adams', 'Brown', 'Clay'] and
     prow['confidence'] == 'clear' and prow['county'] is None and 'Gotham' in prow['note'],
     'topic row keeps public lines and the printed counties of the state, and drops other names')
prow = hwc.to_topic_row({'page': 1, 'name': 'Region 4 Ombudsman', 'organization': None, 'own_site': False,
                         'phone': '614-555-0142', 'other_phones': [], 'address': None, 'hours': None,
                         'statewide': False, 'counties': ['Adams', 'Dark'], 'area_printed': None, 'note': None},
                        [{'url': 'https://aging.example.gov/omb', 'text': omb}], 'OH', 'ombudsman',
                        ['Adams', 'Brown', 'Clay', 'Dark'])
need(prow['confidence'] == 'uncertain' and 'Dark' in prow['note'],
     'topic row with a county the page does not print is uncertain')
prow = hwc.to_topic_row({'page': 1, 'name': 'State Ombudsman', 'organization': None, 'own_site': False,
                         'phone': '800-555-0100', 'other_phones': [], 'address': None, 'hours': None,
                         'statewide': True, 'counties': [], 'area_printed': None, 'note': None},
                        [{'url': 'https://aging.example.gov/omb', 'text': omb}], 'OH', 'ombudsman', ['Adams'])
need(prow['confidence'] == 'clear' and prow['scope'] == 'statewide' and prow['service_area'] == [],
     'topic row for a statewide line is clear with no county list')
leads = hwc.parse_leads('Found these.\n{"pages": [{"county": "Ada County", "url": "https://adacounty.id.gov/veterans"}, '
                        '{"county": "Nowhere", "url": "https://x.gov"}, {"county": "Gem", "url": "https://gem.example.com/v"}]}',
                        ['Ada', 'Gem'])
need([l['county'] for l in leads] == ['Ada', 'Gem'], 'harvest search leads keep only known counties')
need(hwc.official('https://www.co.gem.id.us/veterans', ['.gov', '.us']) and
     not hwc.official('https://gem.example.com/v', ['.gov', '.us']) and
     not hwc.official('https://evil.gov.example.com/v', ['.gov', '.us']) and
     hwc.official('https://www.wyomingveteranscommission.com/x', ['wyomingveteranscommission.com']) and
     not hwc.official('https://badwyomingveteranscommission.com/x', ['wyomingveteranscommission.com']),
     'harvest keeps leads on government hosts, and on a state agency host named in its settings')
need(hwc.parse_leads('no object here', ['Ada']) == [], 'harvest search reply without leads gives none')
page = 'Main Office\nPhone: (520) 207-4960 Fax: 520-207-4961\nToll free 1-800-852-VETS(8387)\nCell 520-555-0100'
need(hwc.find_phone(page, '520-207-4960') == 'ok', 'harvest check finds a printed phone')
need(hwc.find_phone(page, '520-207-4961') == 'fax', 'harvest check drops a fax line')
need(hwc.find_phone(page, '800-852-8387') == 'ok', 'harvest check reads a lettered toll-free line')
need(hwc.find_phone(page, '520-555-0100') == 'cell', 'harvest check drops a cell line')
need(hwc.find_phone(page, '602-555-0199') == 'missing', 'harvest check flags a phone the page does not print')
need(hwc.html_text('<nav>Menu</nav><main><h1>Office</h1><p>1661 N. Swan Road</p><script>x</script></main>')
     == 'Office\n\n1661 N. Swan Road', 'harvest page text keeps the main content only')
need(hwc.looks_blocked('Please complete the CAPTCHA') and not hwc.looks_blocked('Office hours ' * 400),
     'harvest skips a bot check')
row = hwc.to_row({'page': 1, 'office_name': 'Southern Region', 'scope': 'regional', 'city': 'Tucson', 'county': 'Pima',
                  'county_printed': False, 'phone': '520.207.4961', 'other_phones': ['(520) 207-4960', '800-852-8387'],
                  'address': '1661 N. Swan Road', 'hours': None, 'serves': None, 'note': 'Ask jo@example.org'},
                 [{'url': 'https://example.gov/a', 'text': page + '\n1661 N. Swan Road, Tucson'}], 'AZ', 'Agency',
                 ['Pima', 'Yavapai'])
need(row['phone'] == '520-207-4960' and row['other_phones'] == ['800-852-8387'], 'harvest row keeps public lines only')
need(row['confidence'] == 'uncertain' and 'Pima County' in row['note'] and '@' not in row['note'],
     'harvest row with a county the page does not name is uncertain, and emails are dropped')

# The Claude bingo job (scripts/mining/bingo_with_claude.py) keeps only what a group's own page prints.
import bingo_with_claude as bwc  # noqa: E402

bcfg = _json.loads(bwc.CONFIG.read_text())
cover = {x['code']: x.get('coverage') for x in _json.loads(bwc.STATES_FILE.read_text())}
need(set(bcfg['queue']) <= {k for k, v in cover.items() if v in ('none', 'starter')},
     'bingo job: its queue names only states with no list or a starter list')
need(bcfg['state_reserve_usd'] >= bcfg['discover']['max_cost_usd'], 'bingo job: the state reserve covers its search')
need(bwc.listing_site('https://www.eventbrite.com/e/bingo-123') and bwc.listing_site('https://www.findbingo.org/x')
     and not bwc.listing_site('https://www.vfwpost1234.org/bingo'), 'bingo job: listing sites are never read')
need(bwc.listing_site('https://tari.myresourcedirectory.com/index.php/component/cpx/?task=resource.view&id=1'),
     'bingo job: resource directories are never read as a group\'s own page')
need(bwc.time_printed('Doors open at 4:30 pm. Bingo 6:00', '18:00') and not bwc.time_printed('Doors open at 4:30 pm. Bingo 6:00', '06:00')
     and not bwc.time_printed('Bingo at 6:00 pm', '06:00') and bwc.time_printed('Bingo 10:00 a.m.', '10:00')
     and not bwc.time_printed('Bingo 10:00 a.m.', '22:00') and bwc.time_printed('bingo 18:30', '18:30')
     and bwc.time_printed('bingo at 7 o\'clock', '19:00') and not bwc.time_printed('room 106:00', '18:00'),
     'bingo job: a start time must agree with the am or pm the page prints, and a bare early hour is an evening game')
bwc.fb._load_zip_states(ROOT)
bzips = _json.loads((ROOT / 'findbingo-site/zips.json').read_text())
bzip = next(z for z in sorted(bzips) if bwc.fb._state_of_zip(z) == 'AL')
bpage = {'url': 'https://www.post99.example.org/bingo', 'ok': True,
         'text': f'VFW Post 99 Bingo\nEvery Tuesday, doors open 5 pm, early bird 6:30 pm. Open to the public.\n'
                 f'123 Main Street, Sampleville, AL {bzip}\nCall the post at (205) 555-0142.\nUpdated January 2026'}
game = {'page': 1, 'group': 'VFW Post 99', 'place_name': 'VFW Post 99', 'kind': 'hall', 'street': '123 Main Street',
        'city': 'Sampleville', 'zip': bzip, 'phone': '205-555-0142', 'open_to_public': 'yes',
        'public_quote': 'Open to the public', 'current': 'standing',
        'sessions': [{'day': 'Tuesday', 'start': '18:30', 'label': 'Tuesday night bingo', 'monthly': False},
                     {'day': 'Friday', 'start': '19:00', 'label': 'Friday bingo', 'monthly': False}],
        'notes': [{'text': 'Doors open at 5 pm', 'quote': 'doors open 5 pm'},
                  {'text': 'Ask Joe at 205-555-0199', 'quote': 'Call the post'}]}
rec, why = bwc.to_record(game, [bpage], 'AL', bzips, '2026-12-02', bcfg)
need(rec and rec['address'] == f'123 Main Street, Sampleville, AL {bzip}' and rec['phone'] == '205-555-0142'
     and [(x['day'], x['start']) for x in rec['sessions']] == [(2, '18:30')]
     and rec['notes'] == ['The page says the game is open to the public.', 'Doors open at 5 pm.'],
     f'bingo job keeps a printed game, its printed day and time only, and no note with a phone ({why})')
need(bwc.to_record(dict(game, open_to_public='members_only'), [bpage], 'AL', bzips, '2026-12-02', bcfg)[1]
     == 'members only', 'bingo job leaves out members-only games')
need(bwc.to_record(dict(game, street='9 Oak Avenue'), [bpage], 'AL', bzips, '2026-12-02', bcfg)[0] is None,
     'bingo job holds a game whose street the page does not print')
need(bwc.to_record(game, [dict(bpage, text=bpage['text'].replace('2026', '2023'))], 'AL', bzips, '2026-12-02',
                   bcfg)[0] is None, 'bingo job holds a page whose newest year is old')
need(bwc.to_record(dict(game, group='Elks Lodge 99', place_name='Elks Lodge 99', open_to_public='not_stated'),
                   [dict(bpage, text=bpage['text'] + '\nElks Lodge 99')], 'AL', bzips, '2026-12-02', bcfg)[0] is None,
     "bingo job holds a lodge's game when the page does not say the public may play")
need(bwc.leads_from('Here you go {"pages": [{"url": "https://a.example.org/b"}, {"url": "ftp://x"}]}')
     == ['https://a.example.org/b'], 'bingo job reads web page leads only')
need(bwc.leads_from('Found two.\n```json\n{\n  "pages": [\n    {"url": "https://a.org/b", "group": "VFW"},\n'
                    '    {"url": "https://c.org/d"}\n  ]\n}\n```') == ['https://a.org/b', 'https://c.org/d']
     and hwc.parse_topic_leads('{\n "pages": [\n  {"url": "https://a.gov/x"}\n ]\n}') == ['https://a.gov/x'],
     'a search reply whose JSON is spread over lines still gives its pages')
# The footer: kept apart for the bingo job (a group's address is often only there), never for the guide's harvest.
foot_html = ('<main><h1>Bingo</h1><p>Every Tuesday, early bird 6:30 pm</p></main><footer><p>VFW Post 99</p>'
             f'<p>123 Main Street, Sampleville, AL {bzip}</p><p>&copy; 2026</p><nav>Links</nav></footer>')
need(hwc.html_text(foot_html) == 'Bingo\n\nEvery Tuesday, early bird 6:30 pm'
     and hwc.html_text(foot_html, keep_footer=True).endswith(
         f'{hwc.FOOTER_MARK}VFW Post 99\n\n123 Main Street, Sampleville, AL {bzip}\n\n© 2026'),
     'the footer text is kept apart, and only when asked for')
fpage = {'url': 'https://www.post99.example.org/bingo', 'ok': True, 'text': hwc.html_text(foot_html, keep_footer=True)}
fgame = dict(game, phone=None, open_to_public='not_stated', public_quote=None, current='standing', notes=[])
rec, why = bwc.to_record(fgame, [fpage], 'AL', bzips, '2026-12-02', bcfg)
need(rec and rec['address'] == f'123 Main Street, Sampleville, AL {bzip}', f"a group's address in its footer counts ({why})")
need(bwc.to_record(fgame, [dict(fpage, url='https://www.sampleville.al.us/bingo')], 'AL', bzips, '2026-12-02',
                   bcfg)[0] is None, "a city site's footer address is held: it may be the city's offices")
need(bwc.to_record(dict(fgame, current='unclear'), [fpage], 'AL', bzips, '2026-12-02', bcfg)[0] is None,
     "a footer's copyright year does not make a game current")
# The address step: a game page with no street address is read with the same site's contact page.
need(hwc.page_links('<nav><a href="/contact-us">Contact <b>Us</b></a><a href="https://other.org/x">X</a>'
                    '<a href="mailto:a@b.org">mail</a><a href="#top">top</a></nav>', 'https://www.post99.example.org/bingo')
     == [('https://www.post99.example.org/contact-us', 'Contact Us')], "a page's links: same site, http(s), with words")
need(bwc.prints_address(f'123 Main Street, Sampleville, AL {bzip}') and not bwc.prints_address('Call 205-555-0142'),
     'a page that prints a street line and a ZIP code')
npage = dict(bpage, text=bpage['text'].replace(f'123 Main Street, Sampleville, AL {bzip}\n', ''),
             links=[('https://www.post99.example.org/about', 'About'),
                    ('https://www.post99.example.org/contact', 'Contact'),
                    ('https://www.eventbrite.com/contact', 'Contact')])
_reads = []
_fetch = hwc.fetch
hwc.fetch = lambda url, n, keep_footer=False, links=False: (_reads.append(url) or (
    {'url': url, 'ok': True, 'text': f'VFW Post 99\n123 Main Street, Sampleville, AL {bzip}'} if url.endswith('/about')
    else {'url': url, 'ok': False, 'why': 'HTTP 404'}))
found, reads = bwc.contact_page(npage, 6000)
hwc.fetch = _fetch
need(found and found['url'].endswith('/about') and _reads == ['https://www.post99.example.org/contact',
                                                              'https://www.post99.example.org/about'],
     f'the contact page comes first, then about; never a listing site ({_reads})')
cpage = dict(npage, contact={'url': 'https://www.post99.example.org/about', 'text': found['text']})
rec, why = bwc.to_record(game, [cpage], 'AL', bzips, '2026-12-02', bcfg)
need(rec and rec['address'] == f'123 Main Street, Sampleville, AL {bzip}' and len(rec['sources']) == 2
     and 'address' not in rec['sources'][0]['scope'] and rec['sources'][1]['scope'].startswith(
         "The same group's own contact page: address"), f"an address from the group's own contact page is cited ({why})")
need(bwc.to_record(game, [dict(cpage, contact=dict(cpage['contact'], text=found['text'].replace('VFW Post 99', 'Office')))],
                   'AL', bzips, '2026-12-02', bcfg)[0] is None, 'a contact page that does not name the place is not used')
need(bwc.to_record(game, [dict(npage)], 'AL', bzips, '2026-12-02', bcfg)[0] is None,
     'with no contact page, an address the game page does not print is held')

# The Claude mobility job keeps only what a page prints
import mobility_world_with_claude as mwc  # noqa: E402
mpage = {'url': 'https://www.example.gc.ca/en/services/jobs/disability.html',
         'text': 'Opportunities Fund for Persons with Disabilities. Employment and Social Development Canada. '
                 'Call 1-800-622-6232 or apply online. Fonds d\u2019int\u00e9gration.'}
mfam = {'id': 'world-work', 'section': 'work', 'label': 'Job help'}
mitem = {'page': 1, 'name': 'Opportunities Fund', 'name_as_printed': 'Opportunities Fund for Persons with Disabilities',
         'org': 'Employment and Social Development Canada', 'org_as_printed': 'Employment and Social Development Canada',
         'what': 'Funds job help for disabled people.', 'how': 'Apply online.', 'phone': '1 800 622 6232'}
mrow, mwhy = mwc.to_row(mitem, [mpage], 'CA', mfam, '2026-12-02')
need(mrow and mrow['phone'] == '1 800 622 6232' and mrow['sources'] == [mpage['url']]
     and mrow['family'] == 'world-work' and mrow['record_status'] == 'official_source_reviewed',
     f'a mobility row keeps a printed phone and cites the page read ({mwhy})')
need(mwc.to_row(dict(mitem, phone='1 800 555 0100'), [mpage], 'CA', mfam, '2026-12-02')[0]['phone'] == '',
     'a phone the page does not print is dropped')
need(mwc.to_row(dict(mitem, name_as_printed='Jobs Canada', org_as_printed='Service Canada'), [mpage], 'CA', mfam,
                '2026-12-02')[0] is None, 'a service whose name the page does not print is held')
need(mwc.shows('Fonds d\u2019int\u00e9gration.', 'fonds d\u2019int\u00e9gration'), 'a name in another script is matched whole')
need(mwc.clean_url('https://www.sepe.es/a/b;jsessionid=D47D.lx1?x=1&utm_source=y#top') == 'https://www.sepe.es/a/b?x=1',
     'a session id, tracking tag and fragment are cut from a cited address')
need(mwc.to_row(dict(mitem, how_given=False), [mpage], 'CA', mfam, '2026-12-02')[0] is None,
     'a service the page gives no way to reach is held')
need(not mwc.own_page('https://gvs.georgia.gov/'), "a US state's site is never a country's source")
need(not mwc.own_page('https://en.wikipedia.org/wiki/X') and mwc.own_page('https://www.canada.ca/en.html'),
     'an encyclopedia is never read as a source')
mtried = mwc.tried_before('ad', 'start', '2099-01-01')
need(bool(mtried) and all(u.startswith('http') for u in mtried), "a second pass knows the pages the first pass read")
need('Name different pages' in mwc.search_prompt({'name': 'Andorra'}, mfam, mtried)[1]
     and 'Name different pages' not in mwc.search_prompt({'name': 'Andorra'}, mfam)[1],
     'only a second pass asks the search for different pages')

if problems:
    print('\n'.join(problems))
    sys.exit(1)
print('mining pipeline checks passed')
