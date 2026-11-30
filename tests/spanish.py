#!/usr/bin/env python3
"""The guide in Spanish (scripts/build_topic_pages.py): es/index.html for veterans in every state, es/ohio.html for Ohio.

- Every state guide's "En español" option opens the national Spanish page, except Ohio's, which opens the Ohio one;
  the option the state does not use stays in the page, hidden, for switching state in place.
- Both pages are in Spanish (lang="es", a Spanish skip link, Spanish navigation labels), with a symbol beside every
  section heading; the crisis line sits in the page body, never at the top.
- Every source on the national page is an official https page (VA or SSA) shown with the date it was read; an English
  page is marked "(en inglés)", a Spanish one is not.
- The national page and the English front page point to each other with hreflang; the Ohio page links the national one.
- Every link inside the guide resolves, every state's veterans agency is listed, and both pages are in the sitemap.

Run: python3 tests/spanish.py
"""
import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_topic_pages as b  # noqa: E402

BASE = 'https://guide.vethomeguard.org/'
NATIONAL, OHIO = 'es/index.html', 'es/ohio.html'


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def official(url):
    parts = urlsplit(url)
    return parts.scheme == 'https' and any(parts.netloc == d or parts.netloc.endswith('.' + d) for d in b.ES_OFFICIAL)


def resolve(page, href):
    """The file an in-guide link from page opens, and its anchor."""
    target, _, anchor = unescape(href).partition('#')
    target = target.split('?')[0]
    base = page.rsplit('/', 1)[0] + '/' if '/' in page else ''
    if target == '':
        return page, anchor
    path = Path(base + target)
    parts = []
    for part in path.parts:
        if part == '..':
            parts.pop()
        elif part != '.':
            parts.append(part)
    file = '/'.join(parts)
    if target.endswith('/') or file == '':
        file = (file + '/index.html').lstrip('/')
    return file, anchor


def links_resolve(page):
    html = read(page)
    for href in set(re.findall(r'href="([^"]+)"', html)):
        if re.match(r'(https?:|mailto:|tel:|sms:)', href):
            continue
        file, anchor = resolve(page, href)
        assert (ROOT / file).is_file(), f'{page}: missing page {href}'
        if anchor:
            assert f'id="{anchor}"' in read(file), f'{page}: missing anchor {href}'


def main():
    states = json.loads(read('states/registry.json'))

    # Every state's "En español" option: national page except Ohio, which keeps its own; the other one stays hidden.
    for s in states:
        html = read(s['page'])
        shown = re.findall(r'<li><a href="(es/[^"]*)" data-who="spanish[^"]*"', html)
        hidden = re.findall(r'<li hidden><a href="(es/[^"]*)" data-who="spanish[^"]*"', html)
        want = 'es/ohio.html' if s['code'] == 'OH' else 'es/'
        other = 'es/' if s['code'] == 'OH' else 'es/ohio.html'
        assert shown == [want], f'{s["page"]}: visible Spanish link {shown}, want {want}'
        assert hidden == [other], f'{s["page"]}: hidden Spanish link {hidden}, want {other}'
        file, _ = resolve(s['page'], want)
        assert (ROOT / file).is_file(), f'{s["page"]}: {want} does not exist'
        for m in re.finditer(r'<a href="es/[^"]*" data-who="spanish[^"]*"[^>]*>', html):
            assert 'lang="es"' in m[0] and 'hreflang="es"' in m[0], f'{s["page"]}: Spanish option not marked lang="es"'
        # The switching-in-place list: the national option names every state but Ohio.
        codes = re.search(r'data-who="spanish-us"[^>]*data-states="([^"]+)"', html)[1].split()
        assert sorted(codes) == sorted(x['code'] for x in states if x['code'] != 'OH'), s['page']

    for page in (NATIONAL, OHIO):
        html = read(page)
        assert re.search(r'<html lang="es">', html), f'{page}: lang="es"'
        assert '<a class="a11y-skip" href="#main">Saltar al contenido principal</a>' in html, f'{page}: Spanish skip link'
        assert '<nav aria-label="Principal">' in html, f'{page}: Spanish navigation label'
        assert 'aria-label="Main"' not in html, f'{page}: English landmark label'
        main = html[html.index('<main'):html.index('</main>')]
        # A symbol beside every section heading.
        for h2 in re.findall(r'<section aria-labelledby="[^"]+"><h2[^>]*>(.*?)</h2>', main):
            assert h2.startswith('<svg class="vi"'), f'{page}: heading without a symbol: {h2[:60]}'
            assert 'aria-hidden="true"' in h2
        # No crisis or help banner at the top: the hero holds no phone line, and the crisis line is in the body.
        hero = html[html.index('<header'):html.index('</header>')]
        assert 'tel:' not in hero and '988' not in hero, f'{page}: crisis or help line at the top'
        assert 'tel:988' in main, f'{page}: crisis line in the body'
        links_resolve(page)

    html = read(NATIONAL)
    main = html[html.index('<main'):html.index('</main>')]
    # hreflang both ways between the English front page and the national Spanish page; the Ohio page has none.
    for lang, url in (('en', BASE), ('es', BASE + 'es/'), ('x-default', BASE)):
        assert f'<link rel="alternate" hreflang="{lang}" href="{url}">' in html, f'{NATIONAL}: hreflang {lang}'
        assert f'<link rel="alternate" hreflang="{lang}" href="{url}">' in read('index.html'), f'index.html: hreflang {lang}'
    assert '<link rel="canonical" href="https://guide.vethomeguard.org/es/">' in html
    assert 'rel="alternate"' not in read(OHIO), f'{OHIO}: no hreflang pair'
    assert '<link rel="canonical" href="https://guide.vethomeguard.org/es/ohio.html">' in read(OHIO)
    assert 'href="./"' in read(OHIO).split('<main')[1], f'{OHIO}: links the national Spanish page'

    # The core paths, each in its own section.
    for sid in ('interprete', 'salud', 'discapacidad', 'pension', 'consejeria', 'vivienda', 'crisis', 'estados', 'seguro-social'):
        assert f'<section aria-labelledby="{sid}"><h2 id="{sid}">' in main, f'{NATIONAL}: section {sid}'
    for page in ('../va-claims-appeals.html', '../homeless-veterans.html', '../va-pension-aid-attendance.html'):
        assert f'href="{page}" hreflang="en"' in main, f'{NATIONAL}: links {page}'
    for phone in ('tel:8006982411', 'tel:8772228387', 'tel:8779278387', 'tel:8774243838', 'tel:988'):
        assert phone in main, f'{NATIONAL}: {phone}'

    # Sources: official https pages, the date on every source line, English pages marked and Spanish pages not.
    lines = re.findall(r'<p class="small source">(.*?)</p>', main)
    assert len(lines) >= 8, f'{NATIONAL}: {len(lines)} source lines'
    used = set()
    for line in lines:
        assert line.startswith('Fuente: '), line[:60]
        assert line.endswith(f'Revisado el {b.CHECKED_NATIONAL_ES}.'), f'{NATIONAL}: source without the date: {line[-80:]}'
        for m in re.finditer(r'<a href="([^"]+)"([^>]*)>(.*?)</a>( \(en inglés\))?', line):
            url = unescape(m[1])
            assert official(url), f'{NATIONAL}: not an official https source {url}'
            english = url in {u for u, _ in b.EN_SOURCES.values()}
            assert english == bool(m[4]), f'{NATIONAL}: {url} marked wrong (English pages need "(en inglés)")'
            assert english == ('hreflang="en"' in m[2]), f'{NATIONAL}: {url} hreflang'
            used.add(url)
    sources = {u for u, _ in b.ES_SOURCES.values()} | {u for u, _ in b.EN_SOURCES.values()}
    assert used == sources, f'{NATIONAL}: sources listed but not shown: {sources - used}'
    # Every outside link in the cards (not the state table, which links each agency's own site) is official.
    for card in re.findall(r'<div class="card">(.*?)</div>', main, flags=re.S):
        for url in re.findall(r'href="(https?://[^"]+)"', card):
            assert official(unescape(url)), f'{NATIONAL}: outside link not official {url}'
    # Every outside link marked as English or not, never left unmarked when it leads to an English page.
    for url in {u for u, _ in b.EN_SOURCES.values()}:
        for m in re.finditer(r'<a href="' + re.escape(url) + r'"[^>]*>.*?</a>(.{0,13})', main):
            assert m[1].startswith(' (en inglés)'), f'{NATIONAL}: {url} not marked (en inglés)'

    # Every state, D.C. included, in the table, each with its guide.
    rows = re.findall(r'<tr id="estado-([a-z]{2})">(.*?)</tr>', main)
    assert sorted(c.upper() for c, _ in rows) == sorted(s['code'] for s in states), f'{NATIONAL}: states table'
    for code, row in rows:
        s = next(x for x in states if x['code'] == code.upper())
        guide = '../' if s['page'] == 'index.html' else '../' + s['page']
        assert f'href="{guide}" hreflang="en"' in row, f'{NATIONAL}: {code} guide link'

    sitemap = read('sitemap.xml')
    for url in (BASE + 'es/', BASE + 'es/ohio.html'):
        assert f'<loc>{url}</loc>' in sitemap, f'sitemap: {url}'
    print('Spanish pages: national page for', len(states) - 1, 'states, Ohio page for Ohio;', len(used), 'official sources dated.')


if __name__ == '__main__':
    main()
