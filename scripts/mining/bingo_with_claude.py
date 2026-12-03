"""Find Bingo: draft organizer-schedule listings from the groups' own pages, with Claude finding and reading them.

    python3 scripts/mining/bingo_with_claude.py AL            # one state
    python3 scripts/mining/bingo_with_claude.py               # every state in "queue" the ledger does not show yet
    python3 scripts/mining/bingo_with_claude.py AL --dry-run  # no Claude call and no cost: check the settings only
    python3 scripts/mining/bingo_with_claude.py --remerge data/bingo-sources/claude/al-2026-12-02.json  # no cost

This is step 3 of a sourcing round in docs/BINGO-PIPELINE.md, done by a script. Settings are in
data/bingo-sources/claude-bingo.json; every run goes into the shared spend ledger (data/mining/claude-harvest-spend.json,
job "bingo") and bills to the first key in data/mining/claude-accounts.json with room.

1. Claude's web search names pages on organizers' own websites (posts, lodges, parishes, fire companies, senior centers,
   halls, city calendars) that show a public bingo game on a set weekday. Those are leads only: social media, event
   listing sites and directories are never read.
2. The script reads each page itself, once. A page that fails to load, refuses the request or shows a bot check is
   skipped and noted, never worked around.
3. Claude lists the games the page text shows, copying values as printed. The script then checks every value against
   the page text: the group or place name, the street, city and ZIP, each weekday and start time, the phone and each
   note's quote must all be printed on the page, or the value is dropped. A game is held for a person, not listed, when
   its address is not printed, its page shows no sign it is current, it looks paused, or a lodge's page does not say
   the public may play; members-only games are left out.
4. What holds up is merged with scripts/bingo_pipeline.py's own merge (the site's rules, no repeated id or street
   address, counties from the ZIP file). A state with no list before becomes a starter state.

Everything lands on a branch for a person to review before it is published.
"""
import argparse
import contextlib
import datetime
import io
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

import claude_accounts as accounts
import common as c
import harvest_with_claude as hwc

sys.path.insert(1, str(c.ROOT / 'scripts'))
import bingo_pipeline as bp  # noqa: E402
import findbingo_site as fb  # noqa: E402

CONFIG = c.ROOT / 'data/bingo-sources/claude-bingo.json'
OUT_DIR = c.ROOT / 'data/bingo-sources/claude'
STATES_FILE = c.ROOT / 'data/public/bingo-states.json'
SITE_SCRIPT = c.ROOT / 'scripts/findbingo_site.py'
SCHEDULE_NOTE = "Bingo days come from the group's own pages. Days and times can change, so call before you go."
HOURS_NOTE = "Game days come from each place's own published schedule. Call ahead to confirm."
DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
# Membership groups whose games are often for members and guests: listed only when the page says the public may play.
FRATERNAL = re.compile(r'\b(elks?|b\.?\s?p\.?\s?o\.?\s?e|eagles?|aerie|moose|loyal order|lodge)\b', re.I)
# Event listing sites, bingo directories and other hosts that are never a group's own page.
LISTING_SITES = ('allevents.', 'eventbrite.', 'evvnt.', 'meetup.', 'eventective.', '10times.', 'evensi.',
                 'happeningnext.', 'stayhappening.', 'localevents', 'tripadvisor.', 'groupon.', 'bingohalls',
                 'bingonearme', 'bingo-near', 'bingoplayers', 'bingofinder', 'findbingo.', 'ohiobingo.',
                 'vethomeguard.', 'roadtrippers.', 'mapquest.', 'waze.', 'foursquare.', 'restaurantji.',
                 'myresourcedirectory.', 'findhelp.', 'auntbertha.', 'tourism.')
NULLABLE = {'anyOf': [{'type': 'string'}, {'type': 'null'}]}
GAMES_SCHEMA = {
    'type': 'object',
    'properties': {'games': {'type': 'array', 'items': {
        'type': 'object',
        'properties': {
            'page': {'type': 'integer'},
            'group': {'type': 'string'},
            'place_name': {'type': 'string'},
            'kind': {'type': 'string', 'enum': ['hall', 'senior_center']},
            'street': NULLABLE, 'city': NULLABLE, 'zip': NULLABLE, 'phone': NULLABLE,
            'open_to_public': {'type': 'string', 'enum': ['yes', 'members_only', 'not_stated']},
            'public_quote': NULLABLE,
            'current': {'type': 'string', 'enum': ['standing', 'dated_current', 'dated_old', 'suspended', 'unclear']},
            'sessions': {'type': 'array', 'items': {
                'type': 'object',
                'properties': {'day': {'type': 'string', 'enum': DAYS}, 'start': NULLABLE, 'start_printed': NULLABLE,
                               'label': {'type': 'string'}, 'monthly': {'type': 'boolean'}},
                'required': ['day', 'start', 'start_printed', 'label', 'monthly'],
                'additionalProperties': False}},
            'notes': {'type': 'array', 'items': {
                'type': 'object',
                'properties': {'text': {'type': 'string'}, 'quote': {'type': 'string'}},
                'required': ['text', 'quote'], 'additionalProperties': False}},
        },
        'required': ['page', 'group', 'place_name', 'kind', 'street', 'city', 'zip', 'phone', 'open_to_public',
                     'public_quote', 'current', 'sessions', 'notes'],
        'additionalProperties': False,
    }}},
    'required': ['games'],
    'additionalProperties': False,
}


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', (s or '').lower()).strip('-')


def listing_site(url):
    host = hwc.site(url)
    return hwc.aggregator(url) or any(x in host for x in LISTING_SITES)


def day_printed(text, day):
    return bool(re.search(rf'\b{day.lower()}s?\b', text.lower()))


NO_ADDRESS = 'the page does not print a full street address'
# Links whose words or address point to where a group is: tried first, in this order, then the site's home page.
CONTACT_LINKS = [re.compile(p, re.I) for p in (r'contact', r'location|direction|find[\s_-]*us|where[\s_-]*we|visit',
                                              r'about')]
STREET = re.compile(r"\b\d{1,6}\s+[A-Za-z0-9.' ]{2,40}?\b(?:st|street|ave|avenue|rd|road|dr|drive|blvd|boulevard|hwy|"
                    r'highway|ln|lane|pike|way|route|rte|pl|place|ct|court|pkwy|parkway|ter|terrace|cir|circle|trl|trail|'
                    r'sq|square|loop|turnpike|tpke)\b', re.I)


def prints_address(text):
    """The text has what looks like a street line and a five-digit ZIP code."""
    return bool(STREET.search(text) and re.search(r'\b\d{5}\b', text))


def contact_page(page, max_chars):
    """For a game page that prints no full street address: the same site's contact, location or about page, or its
    home page, read once each, at most three. Returns (the first that prints a street line and a ZIP code, or None,
    and what each read gave). Claude still has to find the place's own address there, and the checks still apply."""
    url = page['url']
    tried = {url.split('#')[0].rstrip('/')}
    links = page.get('links') or []
    ranked = [href for rule in CONTACT_LINKS for href, words in links
              if rule.search(words) or rule.search(urllib.parse.urlsplit(href).path)]
    parts = urllib.parse.urlsplit(url)
    reads = []
    for cand in ranked + [f'{parts.scheme}://{parts.netloc}/']:
        key = cand.split('#')[0].rstrip('/')
        if key in tried or listing_site(cand):
            continue
        if len(reads) >= 3:
            break
        tried.add(key)
        got = hwc.fetch(cand, max_chars, keep_footer=True)
        reads.append({k: got[k] for k in ('url', 'ok', 'why') if k in got})
        if got['ok'] and prints_address(got['text']):
            return got, reads
    return None, reads


def held_without_address(code):
    """The pages of games this state's earlier runs held only because the page printed no full street address."""
    urls = []
    for path in sorted(OUT_DIR.glob(f'{code.lower()}-*.json')):
        for h in json.loads(path.read_text()).get('held', []):
            if h.get('why') == NO_ADDRESS and h.get('url') and h['url'] not in urls:
                urls.append(h['url'])
    return urls


def time_printed(text, start):
    """The page prints this start time in some ordinary form (6:30 pm, 6 p.m., 18:30, or 6:30 with no am or pm).
    An am or pm printed after the time must agree with it, and a time printed with neither is taken only from 8:00
    on: bingo does not start before 8 in the morning, so a page's bare "6:00" is an evening game, never 06:00."""
    if not (start and fb.TIME.fullmatch(start)):
        return False
    hh, mm = int(start[:2]), int(start[3:])
    h12, low = hh % 12 or 12, text.lower()
    if hh >= 13 and re.search(rf'(?<![\d:]){hh}:{mm:02d}(?!\d)', low):  # 24-hour clock
        return True
    clock = rf'(?<![\d:]){h12}:{mm:02d}(?!\d)' + ('|' + rf'(?<![\d:]){h12}(?=\s*(?:[ap]\.?\s?m\b|o.?clock))' if mm == 0 else '')
    for m in re.finditer(rf'(?:{clock})\s*([ap])?\.?\s?(m\b)?', low):
        marker = m.group(1) if m.group(2) else None
        if marker:
            if (marker == 'p') == (hh >= 12):
                return True
        elif hh >= 8:
            return True
    return False


def government_site(url):
    host = hwc.site(url)
    return host.endswith(('.gov', '.us')) or '.gov.' in host


def newest_year(text):
    years = [int(y) for y in re.findall(r'\b(20[0-3]\d)\b', text)]
    return max(years) if years else None


def to_record(g, pages, code, zips, today, cfg):
    """One game from Claude, checked against its page. Returns (record, None) or (None, reason held or left out)."""
    page = hwc.page_of(g, pages)
    if not page or not page.get('ok'):
        return None, 'its page number is not one that was read'
    text, url = page['text'], page['url']
    # The footer (kept after hwc.FOOTER_MARK) can give the group's name, address and phone. Everything about the game
    # itself (bingo, days, times, dates, notes) must be in the page body: a footer's copyright year says nothing
    # about whether a game is current.
    body = text.partition(hwc.FOOTER_MARK)[0]
    low = body.lower()
    if 'bingo' not in low and 'beano' not in low:
        return None, 'the page does not say bingo'
    group, place = (g.get('group') or '').strip(), (g.get('place_name') or '').strip()
    name = place if hwc.printed(text, place) else group if hwc.printed(text, group) else ''
    if not name:
        return None, 'the page does not print the group or place name given'
    org = group if hwc.printed(text, group) else name
    public = g.get('open_to_public')
    if public == 'members_only':
        return None, 'members only'
    if public == 'yes' and not hwc.printed(body, g.get('public_quote') or ''):
        public = 'not_stated'
    if public != 'yes' and FRATERNAL.search(org + ' ' + name):
        return None, "a lodge's page that does not say the public may play"
    year = newest_year(body)
    if g.get('current') in ('suspended', 'dated_old'):
        return None, f"the page shows the game {'paused or ended' if g['current'] == 'suspended' else 'with an old date'}"
    if year and year < cfg['current_from_year']:
        return None, f'the newest year the page prints is {year}'
    if g.get('current') == 'unclear' and not year:
        return None, 'the page shows no sign the game is current'
    street, city, zip5 = (g.get('street') or '').strip(), (g.get('city') or '').strip(), (g.get('zip') or '').strip()[:5]
    if re.search(r'\b\d{5}\b', street) or (city and street.lower().endswith(city.lower())):
        street = street.split(',')[0].strip()
    if not (street and city and re.fullmatch(r'\d{5}', zip5)):
        return None, NO_ADDRESS

    def prints(t):
        return bool(t and re.search(rf'\b{zip5}\b', t) and hwc.printed(t, street) and hwc.printed(t, city))
    contact = page.get('contact') or {}
    if prints(text):
        where, where_url = text, url
    elif prints(contact.get('text')) and hwc.printed(contact['text'], name):
        # The same site's contact page, and it names this place: its address is taken as the place's.
        where, where_url = contact['text'], contact['url']
    else:
        return None, 'the street, city or ZIP given is not printed on the page'
    if not hwc.printed(where.partition(hwc.FOOTER_MARK)[0], street) and government_site(where_url):
        return None, "the address is only in a city or county website's footer, which may be its offices"
    if zip5 not in zips or fb._state_of_zip(zip5) != code:
        return None, f'ZIP {zip5} is not a {code} ZIP code the site knows'
    sessions, seen = [], set()
    for s in g.get('sessions') or []:
        if s.get('day') not in DAYS or not day_printed(body, s['day']):
            continue
        start = s.get('start') if time_printed(body, s.get('start')) else None
        if (s['day'], start) in seen:
            continue
        seen.add((s['day'], start))
        label = ' '.join((s.get('label') or f"{s['day']} bingo").split())[:90]
        if s.get('monthly') and 'month' not in label.lower():
            label += ' (not every week; check the schedule)'
        sessions.append({'day': DAYS.index(s['day']), 'start': start, 'label': label, 'organization': org})
    if not sessions:
        return None, 'no weekday it gives is printed on the page'
    notes = []
    for n in (g.get('notes') or [])[:2]:
        note = hwc.no_email(' '.join((n.get('text') or '').split()))
        if re.search(r'\d{3}\D{0,2}\d{3}\D?\d{4}', note):  # a phone number in a note may be a person's own line
            continue
        if note and hwc.printed(body, n.get('quote') or '') and len(note) <= 200:
            notes.append(note if note.endswith('.') else note + '.')
    if public == 'yes':
        notes.insert(0, 'The page says the game is open to the public.')
    phone = hwc.fmt_phone(g.get('phone') or '')
    days = ', '.join(sorted({DAYS[s['day']] + 's' for s in sessions}, key=lambda d: DAYS.index(d[:-1])))
    times = ', '.join(sorted({s['start'] for s in sessions if s['start']}))
    rec = {
        'id': f'{code.lower()}-{slug(city)}-{slug(name)}',
        'state': code, 'kind': g['kind'] if g.get('kind') in ('hall', 'senior_center') else 'hall',
        'name': name, 'organizations': [org],
        'address': f'{street}, {city}, {code} {zip5}', 'city': city, 'zip': zip5, 'county': '',
    }
    phone_url = next((u for t, u in ((text, url), (contact.get('text'), contact.get('url')))
                      if phone and t and hwc.find_phone(t, phone) == 'ok'), None)
    if phone_url:
        rec['phone'] = phone
    rec.update(
        sessions=sessions, schedule_note=SCHEDULE_NOTE, notes=notes, source_url=url,
        source_label=f"{org}: {sessions[0]['label'] if len(sessions) == 1 else 'bingo schedule'}",
        reviewed_on=today,
        sources=[{'url': url, 'reviewed_on': today, 'scope': (
            f"Group's own page: bingo on {days}" + (f' (start {times})' if times else '')
            + ('; address' if where_url == url else '') + ('; phone' if phone_url == url else '')
            + '; read by the Claude bingo job, every value checked against the page text')}],
    )
    if where_url != url or (phone_url and phone_url != url):
        rec['sources'].append({'url': contact['url'], 'reviewed_on': today, 'scope': (
            "The same group's own contact page: " + ' and '.join(
                x for x, u in (('address', where_url), ('phone', phone_url)) if u == contact['url'])
            + '; read by the Claude bingo job, every value checked against the page text')})
    if not rec['notes']:
        del rec['notes']
    return rec, None


def combine(records):
    """Games at one street address become one place with all its sessions."""
    out = {}
    for r in records:
        k = bp.address_key(r['address'], r['zip'])
        if k not in out:
            out[k] = r
            continue
        keep = out[k]
        for o in r['organizations']:
            if o not in keep['organizations']:
                keep['organizations'].append(o)
        have = {(s['day'], s['start']) for s in keep['sessions']}
        keep['sessions'] += [s for s in r['sessions'] if (s['day'], s['start']) not in have]
        keep.setdefault('notes', [])
        keep['notes'] += [n for n in r.get('notes', []) if n not in keep['notes']]
        if not keep['notes']:
            del keep['notes']
        keep['sources'] += [s for s in r['sources'] if s['url'] not in {x['url'] for x in keep['sources']}]
    return list(out.values())


def search_prompt(state, cfg, listed):
    s = cfg['states'].get(state['code'], {})
    system = ('You find web pages for Find Bingo, a free public list of where to play bingo. Name only a page on the '
              'website of the group that runs the game (a VFW or American Legion post, an Elks, Eagles or Moose lodge, '
              'a Knights of Columbus council or parish, a volunteer fire company, a senior or community center, a '
              'bingo hall) or a city or county government calendar. Never a social media page, an event listing or '
              'bingo directory site, a news story, a map or review site, or a page that only links elsewhere. Never '
              'guess an address.')
    skip = (f"\nThese places are already listed, so skip them: {'; '.join(listed[:60])}." if listed else '')
    user = f"""Find pages that show a regular bingo game open to the public in {state['name']}, with the day of the week it is played (every week, or a set week of each month). {s.get('note', '')} {s.get('search_note', '')}
{state['about']}

Spread the search across the state: different cities and towns, and different kinds of groups. Search one query at a time and read its results before the next; you have {cfg['discover']['max_searches']} searches in all, so name every page that fits as you find it. Prefer a page that also prints the address. Give at most {cfg['discover']['max_leads']} pages.{skip}

End your reply with one JSON object and nothing after it:
{{"pages": [{{"url": "<page address>", "group": "<who runs the game>", "city": "<town>"}}]}}
Give each address exactly as the search returned it."""
    return system, user


def read_prompt(state, pages, cfg):
    s = cfg['states'].get(state['code'], {})
    system = ('You read web pages for Find Bingo, a free public list of where to play bingo. You copy facts exactly as '
              'the page prints them and never add anything from outside the page.')
    body = '\n\n'.join(f"=== Page {i}: {p['url']} ===\n{p['text']}" + (
        f"\n\n--- Page {i}, the same website's contact page, {p['contact']['url']}: use it only for the street, city, "
        f"ZIP and phone of the place where page {i}'s game is played, and only when it gives that place's own "
        f"address, never a parish, city or company office somewhere else. ---\n{p['contact']['text']}"
        if p.get('contact') else '') for i, p in enumerate(pages, 1))
    user = f"""These pages were found for {state['name']}. {s.get('note', '')} List each place where one of them shows a bingo game played on a set day of the week, every week or on a set week of each month.

For each place:
- page: the number of the page that shows the game.
- group: the organization that runs the game, as the page names it.
- place_name: the building or venue where it is played, as printed (often the same as the group).
- kind: "senior_center" for a senior center or a center run for older adults, otherwise "hall".
- street, city, zip: the address where the game is played, as printed on that page; null for any part the page does not print. Street is the street line only. Text after "Footer of the page:" is the website's footer: its address is the website owner's, so use it only when the game is played at that group's own post, lodge, hall or center, never for a game held somewhere else.
- phone: the place's or group's own phone number as printed, or null. Never a person's cell or a named contact's own line.
- open_to_public: "yes" if the page says the public, everyone or non-members may play; "members_only" if it says members (and guests) only, or residents only; otherwise "not_stated".
- public_quote: the exact words that say who may play, or null.
- current: "standing" for a standing weekly schedule on a live page, "dated_current" for a calendar or notice dated {cfg['current_from_year']} or later, "dated_old" for one dated earlier, "suspended" if the page says the game is cancelled, paused or ended, otherwise "unclear".
- sessions: one per weekday it is played, with day, start (24-hour HH:MM when the game starts or the first number is called, or null), start_printed (that time exactly as printed, or null), label (a short plain name such as "Thursday night bingo" or "Bingo, first Saturday of each month") and monthly (true when it is played only some weeks of the month).
- notes: at most two short facts a player would want (age limit, when doors open, food, no smoking), each with quote, the exact words on the page. Never a person's name, email or phone number.

Leave out one-time events, raffles and fundraisers with a single date, online bingo, games for residents of a care home, and anything the page only links to. If no page shows such a game, return an empty list.

{body}"""
    return system, [{'role': 'user', 'content': user}]


def leads_from(text):
    found = hwc.reply_list(text, 'pages')
    urls = []
    for item in found if isinstance(found, list) else []:
        url = str(item.get('url') or '').strip() if isinstance(item, dict) else ''
        if url.startswith(('http://', 'https://')) and url not in urls:
            urls.append(url)
    return urls


def existing(code):
    """Records already listed for the state, and the pages they came from."""
    _, records = bp.load()
    mine = [r for c_, _, _, r in records if c_ == code]
    return mine, {s['url'] for r in mine for s in r.get('sources', [])} | {r.get('source_url') for r in mine}


def merge(batch, zip_file):
    """Run the pipeline's own merge on the batch; returns (number added, {id: why skipped})."""
    skipped = {}
    if not batch:
        return 0, skipped
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump(batch, f)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        bp.cmd_merge(argparse.Namespace(batch=f.name, zip_file=zip_file, dry_run=False))
    Path(f.name).unlink()
    for line in out.getvalue().splitlines():
        m = re.match(r'SKIP (\S+): (.*)', line)
        if m:
            skipped[m.group(1)] = m.group(2)
    m = re.search(r'added (\d+) to', out.getvalue())
    return (int(m.group(1)) if m else 0), skipped


def open_starter_state(code, today, run):
    """Make a state with its first organizer-schedule list a starter state, as bingo_pipeline.py merge says to."""
    name = bp._slug(fb.STATES[code]) + '-bingo.json'
    text = SITE_SCRIPT.read_text()
    m = re.search(r'STARTER_FILES = \{[^}]*\}', text)
    if f"'{code}':" not in m.group(0):
        SITE_SCRIPT.write_text(text[:m.end() - 1] + f", '{code}': '{name}'" + '}' + text[m.end():])
    fb.STARTER_FILES[code] = name
    states = json.loads(STATES_FILE.read_text())
    s = next(x for x in states if x['code'] == code)
    if s['coverage'] in ('none', 'pending'):
        s['coverage'] = 'starter'
        s['hours_note'] = HOURS_NOTE
        s['about'] = s['about'].replace(
            "We haven't found a public list of games, so we're building one with help from halls and players.",
            "The state does not publish when games are played, so this list starts with games that groups and senior "
            "centers publish themselves.")
        STATES_FILE.write_text(json.dumps(states, indent=2, ensure_ascii=False) + '\n')
    reg = json.loads(bp.REGISTRY.read_text())
    r = next(x for x in reg['states'] if x['code'] == code)
    r['next'] = (f"Started {today} from organizers' own pages (scripts/mining/bingo_with_claude.py). Add organizer "
                 'schedules in counties with none yet.')
    bp.REGISTRY.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + '\n')
    run['opened_state'] = True


def run_state(code, cfg, today, run, zip_file, dry_run=False):
    states = {s['code']: s for s in json.loads(STATES_FILE.read_text())}
    state = states[code]
    mine, used = existing(code)
    zips = json.loads((c.ROOT / 'findbingo-site/zips.json').read_text())
    fb._load_zip_states(c.ROOT)
    lines = [f"## {state['name']} bingo: organizers' own pages", '']
    if dry_run:
        lines.append(f'Dry run: {len(mine)} places listed now; the search would skip {len(used)} pages already used.')
        hwc.report(lines)
        run['status'] = 'dry_run'
        return run
    blocked = set(cfg.get('blocked_hosts', [])) | set(next((x.get('blocked_hosts') for x in json.loads(
        bp.REGISTRY.read_text())['states'] if x['code'] == code and isinstance(x.get('blocked_hosts'), list)), []))
    settings = cfg['states'].get(code, {})
    addresses = bool(settings.get('addresses')) and settings.get('addresses') == settings.get('pass', 1)
    earlier = settings.get('pages_from')
    if addresses:  # the games earlier runs held for want of an address, each with its group's contact page
        urls, use = held_without_address(code), {'stopped': None}
        lines += ["Pages of games earlier runs held for want of a street address, read again with each group's own "
                  'contact, location or home page, with no new search.']
    elif earlier:  # read again the pages an earlier run read, with no new search
        prior = json.loads((c.ROOT / earlier).read_text())
        urls, use = [p['url'] for p in prior['pages'] if p.get('ok')], {'stopped': None}
        lines += [f'Pages read again from {earlier}, with no new search.']
    else:
        client = accounts.client()
        d = cfg['discover']
        tools = [{'type': d['tool'], 'name': 'web_search', 'max_uses': d['max_searches']}]
        system, user = search_prompt(state, cfg, sorted({f"{r['name']} ({r.get('city', '')})" for r in mine}))
        text, use = hwc.search(cfg, client, tools, system, user, run, d['max_cost_usd'])
        urls = leads_from(text)
        if not urls:  # Claude's own words, for the log only: why no page came back
            tail = ' '.join(text.split())[-400:]
            lines += [f'The search gave no pages. The end of its reply: "{tail}"' if tail else
                      'The search gave no pages and no reply text.']
    wanted, not_taken = [], []
    for url in urls:
        host = hwc.site(url)
        if url in used:
            not_taken.append({'url': url, 'why': 'already the source of a listing'})
        elif listing_site(url):
            not_taken.append({'url': url, 'why': 'a listing, directory or social site, not the group\'s own page'})
        elif any(host == b or host.endswith('.' + b) for b in blocked):
            not_taken.append({'url': url, 'why': 'a host that refuses automated readers'})
        elif len(wanted) < cfg['max_pages']:
            wanted.append({'url': url, 'found_by': 'earlier run' if earlier or addresses else 'search'})
        else:
            not_taken.append({'url': url, 'why': f"over the {cfg['max_pages']}-page cap"})
    pages = hwc.read_pages(wanted, cfg['max_chars_per_page'], keep_footer=True, links=addresses)
    contact_reads = []
    for p in pages if addresses else []:
        if p['ok']:
            found, reads = contact_page(p, cfg.get('max_chars_contact', 6000))
            contact_reads += [dict(r, for_page=p['url']) for r in reads]
            if found:
                p['contact'] = {'url': found['url'], 'text': found['text']}
        p.pop('links', None)
    hwc.page_table(pages, not_taken, lines, run)
    if addresses:
        lines += ['| Contact page | For | Read |', '|---|---|---|'] + [
            f"| {r['url']} | {r['for_page']} | {'yes' if r['ok'] else 'skipped: ' + r['why']} |" for r in contact_reads]
    if use['stopped']:
        lines.append(f"Search: {use['stopped']}.")
    ok = [p for p in pages if p['ok']]
    games, stopped = [], None
    for group in hwc.batches(ok, cfg['batch_chars'] // 2 if addresses else cfg['batch_chars']):
        system, messages = read_prompt(state, group, cfg)
        found, usage = hwc.call_claude(cfg, system, messages, schema=GAMES_SCHEMA, key='games')
        run.update(calls=run['calls'] + 1, cost_usd=round(run['cost_usd'] + usage['cost_usd'], 4))
        if found is None:
            stopped = usage['stopped']
            lines.append(f'A reading call stopped: {stopped}.')
            continue
        games += [(g, group) for g in found]
    kept, held = [], []
    for g, group in games:
        rec, why = to_record(g, group, code, zips, today, cfg)
        page = hwc.page_of(g, group)
        if rec:
            kept.append(rec)
        else:
            held.append({'name': g.get('place_name') or g.get('group'), 'city': g.get('city'),
                         'url': page['url'] if page else None, 'why': why})
    batch = combine(kept)
    for r in batch:  # ids stay unique inside the batch when two places share a name and town
        n, base = 2, r['id']
        while sum(x['id'] == r['id'] for x in batch) > 1:
            r['id'], n = f'{base}-{n}', n + 1
    added, skipped = merge(batch, zip_file)
    if added and code not in fb.STARTER_FILES:
        open_starter_state(code, today, run)
    for r in batch:
        if r['id'] in skipped:
            held.append({'name': r['name'], 'city': r['city'], 'url': r['source_url'], 'why': skipped[r['id']]})
    listed = [r for r in batch if r['id'] not in skipped]
    lines += ['', f'Games read: {len(games)}. Places listed: {added}. Held or left out: {len(held)}.', '',
              '| Listed | Place | Town | Days |', '|---|---|---|---|']
    for r in listed:
        lines.append(f"| yes | {r['name']} | {r['city']} | "
                     + ', '.join(DAYS[s['day']][:3] + (' ' + s['start'] if s['start'] else '') for s in r['sessions'])
                     + ' |')
    for h in held:
        lines.append(f"| no: {h['why']} | {h['name']} | {h.get('city') or ''} | {h.get('url') or ''} |")
    lines.append(f"Model {cfg['model']}: {run['calls']} call(s), {run['searches']} search(es), "
                 f"${run['cost_usd']:.3f} for this state.")
    path = OUT_DIR / f'{code.lower()}-{today}.json'
    n = 2
    while path.exists():
        path, n = OUT_DIR / f'{code.lower()}-{today}-{n}.json', n + 1
    c.write_json(path, {
        'state': code, 'retrieved_on': today, 'read_by': f"scripts/mining/bingo_with_claude.py with {cfg['model']}",
        'how_read': ("Earlier runs' pages of games held for want of a street address, each with the same website's "
                     "contact, location or home page; " if addresses else "Claude's web search named pages; ")
                    + ('the script read each page itself and skipped any that failed, '
                     'refused or showed a bot check. Claude listed the games from the page text, and the script kept '
                     'only values printed on the page. A person reviews the branch before it is published.'),
        'pages': [{k: p[k] for k in ('url', 'ok', 'why', 'kind', 'chars', 'cut') if k in p} for p in pages],
        **({'contact_pages': contact_reads} if addresses else {}),
        'leads_not_taken': not_taken,
        'listed': [r['id'] for r in listed],
        'held': held,
        # The listings in full, so they can be merged again with no new cost if a later step fails (--remerge).
        'records': listed,
    })
    run.update(harvest=path.relative_to(c.ROOT).as_posix(), games_read=len(games), added=added, held=len(held),
               status='stopped' if stopped and not games else 'harvested')
    hwc.report(lines)
    return run


def zip_file_once():
    """The Midwire ZIP file the merge fills counties from, downloaded once per run (its checksum is checked there)."""
    path = Path(tempfile.gettempdir()) / 'midwire-zipcodes.csv'
    if not path.exists():
        path.write_bytes(subprocess.run(['curl', '-sSLf', bp.ZIP_FILE], capture_output=True, check=True).stdout)
    return str(path)


def remerge(paths):
    """Merge the listings saved in earlier run records again, with no Claude call and no cost."""
    zip_file = zip_file_once()
    for path in paths:
        saved = json.loads(Path(path).read_text())
        code, batch = saved['state'], saved.get('records') or []
        added, skipped = merge(batch, zip_file)
        if added and code not in fb.STARTER_FILES:
            open_starter_state(code, saved['retrieved_on'], {})
        print(f'{path}: {added} added' + ''.join(f'; {k} not added: {v}' for k, v in skipped.items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('state', nargs='?', help='a state code')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--remerge', nargs='+', metavar='RUN_RECORD',
                    help='merge the listings saved in these data/bingo-sources/claude/ files again, with no Claude call')
    args = ap.parse_args()
    if args.remerge:
        remerge(args.remerge)
        return
    cfg = json.loads(CONFIG.read_text())
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    ledger = hwc.read_ledger()

    def done(code):
        want = cfg['states'].get(code, {}).get('pass', 1)
        return any(r.get('job') == 'bingo' and r['state'] == code and r.get('pass', 1) >= want
                   and r.get('status') != 'error' for r in ledger['runs'])
    queue = [args.state.upper()] if args.state else [q for q in cfg['queue'] if not done(q)]
    hwc.output(bingo_states=' '.join(queue))
    zip_file = None
    errors, started, empty, retried = 0, datetime.datetime.now(), set(), set()
    first_new = len(ledger['runs'])
    while queue:
        code = queue.pop(0)
        minutes = (datetime.datetime.now() - started).total_seconds() / 60
        if minutes > cfg['max_minutes']:
            hwc.report([f'Stopped before {code}: this run has taken {minutes:.0f} minutes; the next push picks it up.'])
            break
        acct, why = accounts.pick(ledger, today, cfg['state_reserve_usd'], empty)
        if not acct and not args.dry_run:
            hwc.report([f"Stopped before {code}: no key has room for a state that can cost up to "
                        f"${cfg['state_reserve_usd']:.2f} ({'; '.join(why)})."])
            break
        run = {'job': 'bingo', 'state': code, 'date': today, 'calls': 0, 'searches': 0, 'cost_usd': 0.0,
               'pass': cfg['states'].get(code, {}).get('pass', 1),
               'key': acct['secret'] if acct else accounts.DEFAULT_KEY}
        try:
            if not args.dry_run and zip_file is None:
                zip_file = zip_file_once()
            run_state(code, cfg, today, run, zip_file, args.dry_run)
        except Exception as e:  # noqa: BLE001 - record what was spent, then go on or stop
            run.update(status='error', error=f'{type(e).__name__}: {str(e)[:300]}')
            if accounts.out_of_credit(e) and code not in retried:
                empty.add(run['key'])
                retried.add(code)
                queue.insert(0, code)
                hwc.report([f"{code}: the {run['key']} credit ran out; moving to the next key."])
            else:
                hwc.report([f'{code} stopped with an error: {run["error"]}'])
                errors += 1
        else:
            errors = 0
        if args.dry_run:
            continue
        ledger['runs'].append(run)
        c.write_json(hwc.LEDGER, ledger)
        print(f"{code}: {run['status']}, ${run['cost_usd']:.3f} on {run['key']}; ledger total ${accounts.spent(ledger):.2f}")
        if errors >= 2:
            hwc.report(['Stopped: two states in a row ended with an error.'])
            break
    hwc.output(bingo_done=' '.join(r['state'] for r in ledger['runs'][first_new:] if r.get('job') == 'bingo'
                                   and r.get('status') != 'error'))
    hwc.report([f'Spend ledger by key: {accounts.summary(ledger)}.'])


if __name__ == '__main__':
    main()
