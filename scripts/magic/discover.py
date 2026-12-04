"""One-off probe of the data sources for the Magic store finder (run in GitHub Actions; prints to the job log).
Reads public pages only, one request at a time, and checks robots.txt first."""
import json, re, sys, time, urllib.request, urllib.parse, urllib.robotparser

UA = 'FindBingoMagicIndex/0.1 (+https://www.findbingo.org/magic/)'
ROBOTS = {}


def allowed(url):
    p = urllib.parse.urlsplit(url)
    base = f'{p.scheme}://{p.netloc}'
    if base not in ROBOTS:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + '/robots.txt', headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                rp.parse(r.read().decode('utf-8', 'replace').splitlines())
        except Exception:
            rp.parse([])
        ROBOTS[base] = rp
    return ROBOTS[base].can_fetch(UA, url)


def get(url, data=None, headers=None, check=True):
    if check and not allowed(url):
        print('  robots.txt disallows', url)
        return None, None
    h = {'User-Agent': UA, 'Accept': '*/*'}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=200) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:300]
    except Exception as e:
        return None, repr(e)


def robots_text(base):
    s, t = get(base + '/robots.txt', check=False)
    return t if s == 200 else f'({s})'


def section(t):
    print('\n' + '=' * 8, t, '=' * 8, flush=True)


section('Wizards locator: the HTML of a search page')
print(robots_text('https://locator.wizards.com'))
def text_of(h):
    return re.sub(r'\s+', ' ', re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>', ' ', h or '', flags=re.S))
s, html = get('https://locator.wizards.com/search?searchType=stores&query=Columbus%2C%20OH&page=1')
html = html or ''
i = html.find('Midwest Cards')
print('first store at', i, 'premium words', len(re.findall(r'premium', html, re.I)), 'advanced', len(re.findall(r'advanced', html, re.I)))
print(re.sub(r'\s+', ' ', html[max(0, i - 2500):i + 7000]))
paths = sorted({m for m in re.findall(r'href="(/[^"]*)"', html) if not m.startswith('/assets')})
print('paths', paths[:60])
print('data attrs', sorted(set(re.findall(r'data-[a-z-]+', html)))[:60])
for q, extra in (('Columbus%2C%20OH', '&page=2'), ('Dayton%2C%20OH', '&page=1'), ('Dayton%2C%20OH', '&page=1&distance=80467'), ('Ohio', '&page=1')):
    u = f'https://locator.wizards.com/search?searchType=stores&query={q}{extra}'
    s, h = get(u)
    t = text_of(h)
    j = t.find('Showing')
    print('\n', u, s, len(h or ''), t[j:j + 500] if j >= 0 else t[:300])
    time.sleep(1)

