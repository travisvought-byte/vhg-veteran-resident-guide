"""lastmod dates for the guide's sitemap (guide.vethomeguard.org/sitemap.xml).

A page's lastmod is the newest date the page itself says one of its sources was checked, reviewed, verified or retrieved
("Checked October 8, 2026", "reviewed, December 2, 2026", "Revisado el 8 de octubre de 2026"): the dates the canonical data
carries for each listing and source, as the reader sees them. So lastmod moves only when a listing or source on the page is
checked again. A page that states no such date (an about page, a form, a hub) gets no lastmod rather than a made-up one, as
the findbingo.org sitemap does (findbingo_site.page_dates). Scripts and styles are left out, so data a page carries but does
not show never dates it.
"""
import re
from datetime import date
from html import unescape

MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
HIDDEN = re.compile(r'<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->', re.S | re.I)
TAG = re.compile(r'<[^>]+>')
WORD = r'(?:re)?(?:checked|reviewed|verified|retrieved|confirmed)'
ENGLISH = re.compile(WORD + r'\b[\s,:]+(?:on\s+|as of\s+)?(?:(' + '|'.join(MONTHS) + r')\s+(\d{1,2}),\s+(20\d\d)|(20\d\d)-(\d\d)-(\d\d))', re.I)
SPANISH = re.compile(r'\b(?:revisad[oa]s?|verificad[oa]s?|consultad[oa]s?|comprobad[oa]s?)\b[\s,:]+(?:el\s+)?(\d{1,2})\s+de\s+(' + '|'.join(MESES)
                     + r')\s+de\s+(20\d\d)', re.I)


def page_dates(html):
    """Every check date the page shows, as dates."""
    text = unescape(TAG.sub(' ', HIDDEN.sub(' ', html)))
    text = re.sub(r'\s+', ' ', text)
    out = []
    for m in ENGLISH.finditer(text):
        try:
            if m.group(1):
                out.append(date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2))))
            else:
                out.append(date(int(m.group(4)), int(m.group(5)), int(m.group(6))))
        except ValueError:
            continue
    for m in SPANISH.finditer(text):
        try:
            out.append(date(int(m.group(3)), MESES.index(m.group(2).lower()) + 1, int(m.group(1))))
        except ValueError:
            continue
    return out


def lastmod(html):
    """'YYYY-MM-DD', the newest check date the page shows, or None."""
    found = page_dates(html)
    return max(found).isoformat() if found else None


def sitemap(urls, base, read):
    """The sitemap XML for urls (each starting with base). read(key) gives a page's HTML ('index.html' for the root,
    'counties/oh/' as 'counties/oh/index.html'), or None when there is no such page."""
    rows = []
    for u in urls:
        key = u[len(base):] if u.startswith(base) else ''
        key = key + 'index.html' if key == '' or key.endswith('/') else key
        html = read(key)
        when = lastmod(html) if isinstance(html, str) else None
        rows.append('  <url><loc>' + u.replace('&', '&amp;') + '</loc>' + (f'<lastmod>{when}</lastmod>' if when else '') + '</url>\n')
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(rows) + '</urlset>\n'
