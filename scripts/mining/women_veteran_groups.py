"""Women veteran groups in every state, D.C. and territory, from the IRS lists (December 11, 2026).

Emily's Guide (scripts/build_emily.py) lists, for each state, the nonprofits whose own registered name says they are
for women veterans or servicewomen. Two IRS files, both official datasets (evidence B):

- the Exempt Organizations Business Master File, region files eo1.csv to eo4.csv (every group the IRS recognizes as
  tax-exempt, by state): name, city, ZIP, IRS subsection, ruling year, NTEE code, latest return period and the
  asset, income and revenue amounts the IRS shows. Only groups in good standing (STATUS 01) are kept.
- the 990-N e-Postcard file: the website a small group gave the IRS, and the latest year it filed a postcard.

Left out on purpose: the STREET line and the in-care-of name (ICO). For small groups the IRS address is often an
officer's home, and the in-care-of line is a person's name; the guide never publishes personal names or home
addresses (docs/MINING.md). City and ZIP stay, as the IRS gives them. No pins: a group's place on the page is its city.

A group is a match when its name says women and veterans (or military service) together, or names a women's
service branch association. The name test is written out in MATCH and SKIP so anyone can check it.

The IRS host is not reachable from every machine, so this runs in GitHub Actions (.github/workflows/women-veterans.yml):
  python3 scripts/mining/women_veteran_groups.py <download folder>
It writes data/public/women-veterans/groups.json.
"""
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'data/public/women-veterans/groups.json'
BMF = 'https://www.irs.gov/pub/irs-soi/eo{n}.csv'
BMF_PAGE = 'https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf'
EPOSTCARD = 'https://apps.irs.gov/pub/epostcard/data-download-epostcard.zip'
EPOSTCARD_PAGE = 'https://www.irs.gov/charities-non-profits/tax-exempt-organization-search-bulk-data-downloads'
UA = 'VHG-Veteran-Resource-Guide/1.0 (+https://guide.vethomeguard.org/)'

# The guide's states, D.C. and territories.
PLACES = [s['code'] for s in json.loads((ROOT / 'states/registry.json').read_text())]

MATCH = [
    re.compile(r"\b(women|womens|woman|female|lady|ladies)\b.{0,40}\b(veteran|veterans|vets|military|servicemembers?|warriors?|marines|soldiers|sailors|airmen|armed forces|army|navy|air force|coast guard)\b", re.I),
    re.compile(r"\b(veteran|veterans|vets|military)\b.{0,30}\b(women|womens|woman|female)\b", re.I),
    re.compile(r"\bservice ?wom[ae]ns?\b", re.I),
    # National groups for women veterans whose names do not say so.
    re.compile(r"\b(final salute|grace after fire)\b", re.I),
    re.compile(r"\b(womens? army corps|wac veterans|women marines|wives? and women in the military|women in military service|"
               r"women airforce service pilots|navy waves|women'?s overseas service league|she served|sister veterans?)\b", re.I),
]
# Names that use the words for something else: auxiliaries of men's posts, and groups for wives and mothers of service
# members rather than for women who served.
SKIP = re.compile(r"\b(auxiliary|ladies auxiliary|mothers? of|gold star mothers?|blue star mothers?|wives club|spouses? club|"
                  r"officers wives|military wives|military spouses?)\b", re.I)
SUBSECTIONS = {'03', '04', '07', '08', '10', '19', '23'}


def get(url, timeout=600):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (404, 410) or attempt == 3:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 3:
                raise
        time.sleep(5 * (attempt + 1))


def fetch_to(dest, url, member=None):
    if dest.exists() and dest.stat().st_size > 0:
        return
    print('fetching', url, flush=True)
    blob = get(url)
    if member:
        zf = zipfile.ZipFile(io.BytesIO(blob))
        names = [n for n in zf.namelist() if re.fullmatch(member, n.split('/')[-1], re.I)]
        blob = zf.read(sorted(names)[-1])
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(blob)


def read_csv(path):
    raw = path.read_bytes()
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('latin-1')
    return csv.DictReader(io.StringIO(text))


def is_match(name):
    if not name or SKIP.search(name):
        return False
    return any(m.search(name) for m in MATCH)


def smart_title(name):
    small = {'of', 'and', 'the', 'for', 'in', 'on', 'at', 'to', 'a', 'an', 'by'}
    keep = {'USA', 'US', 'WAC', 'VFW', 'DAV', 'AMVETS', 'II', 'III', 'IV', 'LLC', 'INC', 'NC', 'PA', 'WAVES', 'USMC'}
    out = []
    for i, w in enumerate(name.split()):
        bare = re.sub(r'[^A-Za-z]', '', w).upper()
        if bare in keep:
            out.append(w.upper() if bare != 'INC' else 'Inc')
        elif i and w.lower() in small:
            out.append(w.lower())
        else:
            out.append(w[:1].upper() + w[1:].lower())
    return ' '.join(out)


def clean_url(url):
    u = (url or '').strip()
    if not u or u.upper() in ('N/A', 'NA', 'NONE', '0') or ' ' in u or '.' not in u or '@' in u:
        return ''
    if not re.match(r'^https?://', u, re.I):
        u = 'https://' + u
    return u.rstrip('/')


def amount(v):
    v = (v or '').strip()
    return int(v) if v.isdigit() else None


def main(src):
    src = Path(src)
    for n in (1, 2, 3, 4):
        fetch_to(src / f'eo{n}.csv', BMF.format(n=n))
    fetch_to(src / 'epostcard.txt', EPOSTCARD, r'.*\.txt')
    groups = {}
    for n in (1, 2, 3, 4):
        for r in read_csv(src / f'eo{n}.csv'):
            st = (r.get('STATE') or '').strip()
            if st not in PLACES or (r.get('STATUS') or '').strip() != '01':
                continue
            if (r.get('SUBSECTION') or '').strip().zfill(2) not in SUBSECTIONS:
                continue
            name = (r.get('NAME') or '').strip()
            sort = (r.get('SORT_NAME') or '').strip()
            if not (is_match(name) or is_match(sort)):
                continue
            ein = (r.get('EIN') or '').strip()
            groups[ein] = {
                'ein': ein, 'name': smart_title(name), 'irs_name': name, 'sort_name': sort,
                'city': smart_title((r.get('CITY') or '').strip()), 'state': st, 'zip': (r.get('ZIP') or '')[:5],
                'subsection': (r.get('SUBSECTION') or '').strip().zfill(2), 'affiliation': (r.get('AFFILIATION') or '').strip(),
                'classification': (r.get('CLASSIFICATION') or '').strip(), 'ruling': (r.get('RULING') or '').strip(),
                'deductibility': (r.get('DEDUCTIBILITY') or '').strip(), 'foundation': (r.get('FOUNDATION') or '').strip(),
                'organization': (r.get('ORGANIZATION') or '').strip(), 'group': (r.get('GROUP') or '').strip(),
                'ntee': (r.get('NTEE_CD') or '').strip(), 'tax_period': (r.get('TAX_PERIOD') or '').strip(),
                'asset_amount': amount(r.get('ASSET_AMT')), 'income_amount': amount(r.get('INCOME_AMT')),
                'revenue_amount': amount(r.get('REVENUE_AMT')), 'website': '', 'postcard_year': '',
                'irs_check': f'https://apps.irs.gov/app/eos/details/?ein={ein}',
            }
    hits = 0
    with (src / 'epostcard.txt').open(encoding='latin-1') as fh:
        for line in fh:
            f = line.rstrip('\r\n').split('|')
            if len(f) < 8 or f[0] not in groups:
                continue
            g = groups[f[0]]
            if f[1].strip() >= g['postcard_year']:
                g['postcard_year'] = f[1].strip()
                url = clean_url(f[7])
                if url:
                    g['website'] = url
                    hits += 1
    rows = sorted(groups.values(), key=lambda g: (g['state'], g['city'], g['name']))
    by_state = {}
    for g in rows:
        by_state[g['state']] = by_state.get(g['state'], 0) + 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        'about': 'Nonprofits whose IRS-registered name says they are for women veterans or servicewomen, by state. '
                 'Generated by scripts/mining/women_veteran_groups.py from the IRS files; do not edit by hand. Street '
                 'lines and in-care-of names are left out on purpose (often a home address or a person).',
        'sources': [
            {'publisher': 'Internal Revenue Service', 'title': 'Exempt Organizations Business Master File Extract (EO BMF), region files 1 to 4',
             'url': BMF_PAGE, 'files': [BMF.format(n=n) for n in (1, 2, 3, 4)]},
            {'publisher': 'Internal Revenue Service', 'title': 'Form 990-N (e-Postcard) bulk data', 'url': EPOSTCARD_PAGE,
             'files': [EPOSTCARD]},
        ],
        'retrieved_on': date.today().isoformat(), 'evidence_level': 'B', 'review_method': 'official_dataset',
        'match_rule': 'name says women (or female, servicewomen) and veterans or military service, or names a women\'s '
                      'service association; auxiliaries and groups for wives or mothers of service members are left out',
        'count': len(rows), 'by_state': by_state, 'groups': rows,
    }, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'women veteran groups: {len(rows)} in {len(by_state)} places, {hits} with a website from the 990-N', flush=True)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/irs')
