"""Wizards Play Network stores from the Wizards Store & Event Locator (locator.wizards.com), Wizards' own list of the
stores that run Magic events.

The locator's search pages are public and listed in its sitemap; its robots.txt allows everything but /api/ and /auth/,
and this reads only search pages, the way a visitor would (searchType=stores&query=<town>, the template the site
publishes in its own SearchAction markup). Results come sorted by distance, ten to a page, so each town is read
outward until the stores are farther than RADIUS_MI. One request at a time, a second apart (mine.py's HOSTS).

Each store card on the page carries its name, the locator's store number, the street address, a website and a phone.
The locator gives no coordinates; mine.py places the pins.
"""
import html
import re
import urllib.parse

BASE = 'https://locator.wizards.com/search'
RADIUS_MI = 32
MAX_PAGES = 15
# Towns to search from, spread so that circles of RADIUS_MI cover the state.
TOWNS = {
    'OH': ('Columbus', 'Cleveland', 'Cincinnati', 'Toledo', 'Dayton', 'Akron', 'Youngstown', 'Canton', 'Ashtabula', 'Sandusky',
           'Findlay', 'Defiance', 'Lima', 'Celina', 'Greenville', 'Bellefontaine', 'Marion', 'Mansfield', 'Wooster', 'New Philadelphia',
           'Steubenville', 'Cambridge', 'Coshocton', 'Zanesville', 'Marietta', 'Athens', 'Gallipolis', 'Portsmouth', 'Chillicothe',
           'Hillsboro', 'Wilmington', 'Springfield', 'Bryan', 'Tiffin', 'Lancaster', 'Mount Vernon'),
}
STATE_ZIP = {'OH': re.compile(r'^4[345]\d{3}$')}
CARD = re.compile(r'data-testid="searchResultsStoreItem"(.*?)(?=data-testid="searchResultsStoreItem"|data-testid="searchResultsPagination"|</section></section>|$)', re.S)
NAME = re.compile(r'storeId=(\d+)"[^>]*>(.*?)</a>', re.S)
ADDRESS = re.compile(r'data-testid="storeCardAddress".*?<span class="[^"]*flex-1[^"]*">(.*?)</span>', re.S)
DISTANCE = re.compile(r'data-testid="storeCardDistance">([\d.,]+)', re.S)
WEBSITE = re.compile(r'data-testid="storeCardWebsite".*?href="([^"]+)"', re.S)
PHONE = re.compile(r'data-testid="storeCardPhone".*?href="tel:([^"]+)"', re.S)
TOWN_AFTER_STREET = re.compile(
    r'^(.*\b(?:St|Street|Rd|Road|Ave|Avenue|Blvd|Boulevard|Dr|Drive|Pike|Way|Ln|Lane|Ct|Court|Pkwy|Parkway|Hwy|Highway|Cir|Circle|'
    r'Pl|Place|Ter|Terrace|Trl|Trail|Sq|Square|Plaza|Pkway|Tpke|Turnpike)\.?'
    r'(?:\s+(?:Suite|Ste|Unit|Apt|Bldg|Building|Space|Lot|#)\.?\s*#?[\w&-]+)?)\s+([A-Z][A-Za-z.\'-]*(?:\s+[A-Z][A-Za-z.\'-]*){0,2})$')
SHOWING = re.compile(r'Showing\s+[\d,]+\D+?([\d,]+)\s+of\s+([\d,]+)')


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<!--.*?-->|<[^>]+>', '', s or ''))).strip()


def phone_of(raw):
    digits = re.sub(r'\D', '', raw or '')
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    return f'{digits[:3]}-{digits[3:6]}-{digits[6:]}' if len(digits) == 10 else ''


def split_address(full, state):
    """'401 N Front St STE 95, Columbus, OH, 43215, United States' -> ('401 N Front St STE 95', 'Columbus', '43215').
    Returns None when the address is not in the state."""
    a = re.sub(r',?\s*(United States|USA|US)\.?\s*$', '', full.strip(), flags=re.I)
    m = re.search(rf',?\s*\b({state}|Ohio)\b\.?,?\s*(\d{{5}})(-\d{{4}})?\s*$', a, flags=re.I)
    if not m or not STATE_ZIP[state].match(m.group(2)):
        return None
    head = a[:m.start()].strip(' ,')
    if ',' in head:
        street, city = head.rsplit(',', 1)
        return street.strip(' ,'), city.strip(), m.group(2)
    # '5204 Detroit Road Sheffield': the town follows the last street word (and a suite number, if any).
    t = TOWN_AFTER_STREET.match(head)
    if t:
        return t.group(1).strip(), t.group(2).strip(), m.group(2)
    return head, '', m.group(2)


def website_of(raw):
    w = html.unescape(raw or '').strip()
    if not w:
        return ''
    if not re.match(r'https?://', w, re.I):
        w = 'https://' + w
    host = urllib.parse.urlsplit(w).netloc.lower()
    # Some cards carry Wizards' own pages in place of the store's: not the store's website.
    return '' if not host or host.endswith('wizards.com') else w


def parse(page, state):
    """[(store row, miles)] from one search page, and (last shown, total)."""
    rows = []
    for card in CARD.findall(page):
        n = NAME.search(card)
        a = ADDRESS.search(card)
        if not n or not a:
            continue
        parts = split_address(text(a.group(1)), state)
        d = DISTANCE.search(card)
        miles = float(d.group(1).replace(',', '')) if d else None
        if not parts:
            rows.append((None, miles))
            continue
        street, city, zip5 = parts
        w = WEBSITE.search(card)
        p = PHONE.search(card)
        rows.append(({'wpn_id': n.group(1), 'name': text(n.group(2)), 'address': street, 'city': city, 'zip': zip5,
                      'website': website_of(w.group(1)) if w else '', 'phone': phone_of(p.group(1)) if p else '',
                      'wpn': True, 'source': 'wpn'}, miles))
    s = SHOWING.search(text(page))
    shown = (int(s.group(1).replace(',', '')), int(s.group(2).replace(',', ''))) if s else (0, 0)
    return rows, shown


def leads(state, get, note, log):
    """Every store the locator lists in the state, once each. get(url) -> (status, html)."""
    found, read, failed = {}, 0, []
    for town in TOWNS.get(state, ()):
        query = f'{town}, {state}'
        for page_no in range(1, MAX_PAGES + 1):
            url = BASE + '?' + urllib.parse.urlencode({'searchType': 'stores', 'query': query, 'page': page_no, 'distance': 80467})
            status, page = get(url)
            read += 1
            if status != 200 or 'searchResultsStoreItem' not in (page or ''):
                if status != 200:
                    failed.append(f'{town} page {page_no}: {status}')
                break
            rows, (last, total) = parse(page, state)
            for row, miles in rows:
                if row and row['wpn_id'] not in found:
                    row['source_url'] = BASE + '?' + urllib.parse.urlencode(
                        {'searchType': 'stores', 'query': query, 'page': page_no, 'storeId': row['wpn_id']})
                    found[row['wpn_id']] = row
            nearest = min((m for _, m in rows if m is not None), default=None)
            if not rows or last >= total or (nearest is not None and nearest > RADIUS_MI):
                break
    if failed:
        log['skipped'].append({'source': 'wizards locator', 'why': '; '.join(failed[:20])})
    rows = list(found.values())
    for r in rows:
        r.pop('wpn_id', None)
    note('wizards locator pages read', read, 'stores in the state', len(rows))
    return rows
