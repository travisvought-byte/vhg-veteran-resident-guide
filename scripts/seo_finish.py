#!/usr/bin/env python3
"""Structured data for search engines on every public guide page that has none of its own.

Run last on every page by scripts/a11y_finish.py (finish_named), so build_public.py and the tests that rebuild
single pages agree. A page that already carries JSON-LD (county offices, the justice page,
opportunity pages) keeps its own. Every other indexable guide page gets:
  - WebSite on the front page, WebPage everywhere else, named from the page's own <title> and description;
  - BreadcrumbList following the page's folders (each folder step named as that folder's own index page is titled).
Only facts the page already states go in. Find Bingo (bingo-site/, findbingo-site/), test fixtures, pages that
forward elsewhere, noindex pages, the script-free world/lite/ copies and pages whose canonical home is another site
are left alone.
"""
import html
import json
import re
from functools import lru_cache
from pathlib import Path

from state_registry import BASE_URL

ROOT = Path(__file__).resolve().parents[1]
SKIP = ('bingo-site/', 'findbingo-site/', 'tests/', 'templates/', 'flyers/', 'research/', 'docs/', 'world/lite/')
SITE_NAME = 'Veteran Resource Guide'
# Each folder's index page, named as its own title names it (short form).
FOLDERS = {
    'counties': 'County veterans service offices in every state',
    'va-locations': 'VA medical centers, clinics and Vet Centers by state',
    'world': 'Veterans living abroad',
    'es': 'Guía de recursos para veteranos, en español',
    'bad-paper': 'Bad paper discharge? What you can still get, and how to upgrade it',
    'contractors': 'Find Ohio contractors and get several bids',
    'help-at-home': 'Help at home for veterans in Morrow and Knox counties, Ohio',
    'opportunities': 'Veteran programs, grants, scholarships and events by state',
}


@lru_cache(maxsize=1)
def state_names():
    return {s['code'].lower(): s['name'] for s in json.loads((ROOT / 'states/registry.json').read_text())}


def ld(data):
    return ''.join('<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace('</', '<\\/') + '</script>'
                   for d in data)


def _head(text):
    end = text.find('</head>')
    return text[:end] if end >= 0 else ''


def _meta(head, pattern):
    m = re.search(pattern, head, re.S | re.I)
    return html.unescape(m.group(1)).strip() if m else ''


def title_of(text):
    return re.sub(r'\s+', ' ', _meta(_head(text), r'<title>(.*?)</title>'))


def short_name(title):
    """'Alaska county veterans offices | Veteran Resource Guide' -> 'Alaska county veterans offices'."""
    return re.split(r' \| | — | - ', title, maxsplit=1)[0].strip() or title


def indexable(name, text):
    if not (name.endswith('.html') and isinstance(text, str)) or name.startswith(SKIP):
        return False
    head = _head(text)
    if not head or 'application/ld+json' in text:
        return False
    if re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', head, re.I) or re.search(r'http-equiv=["\']?refresh', head, re.I):
        return False
    canonical = _meta(head, r'<link rel="canonical" href="([^"]*)"')
    return not canonical or canonical.startswith(BASE_URL)


def url_of(name, text):
    canonical = _meta(_head(text), r'<link rel="canonical" href="([^"]*)"')
    if canonical:
        return canonical
    return BASE_URL + (name[:-len('index.html')] if name.endswith('index.html') else name)


def crumbs(name):
    """Home, then each folder above this page that has an index page, then (added by the caller) this page."""
    trail = [(SITE_NAME, BASE_URL)]
    parts = name.split('/')[:-1]
    if name.endswith('/index.html'):
        parts = parts[:-1]
    if parts and parts[0] in FOLDERS:
        trail.append((FOLDERS[parts[0]], BASE_URL + parts[0] + '/'))
        if len(parts) > 1 and parts[1] in state_names():
            trail.append((state_names()[parts[1]], BASE_URL + '/'.join(parts[:2]) + '/'))
    return trail


def structured(name, text):
    head = _head(text)
    title = title_of(text)
    if not title:
        return ''
    url = url_of(name, text)
    lang = _meta(text[:400], r'<html[^>]*\blang="([^"]+)"') or 'en'
    desc = _meta(head, r'<meta name="description" content="([^"]*)"')
    site = {'@type': 'WebSite', 'name': SITE_NAME, 'url': BASE_URL}
    if name == 'index.html':
        page = {'@context': 'https://schema.org', **site, 'inLanguage': lang}
        if desc:
            page['description'] = desc
        if 'Veteran Home Guardians' in text:
            page['publisher'] = {'@type': 'Organization', 'name': 'Veteran Home Guardians', 'url': 'https://www.vethomeguard.org/'}
        return ld([page])
    page = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': title, 'url': url, 'inLanguage': lang,
            'isPartOf': site}
    if desc:
        page['description'] = desc
    trail = crumbs(name) + [(short_name(title), url)]
    items = [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(trail)]
    return ld([page, {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': items}])


def add_one(name, text):
    """The page with its structured data, or the page unchanged."""
    if indexable(name, text):
        block = structured(name, text)
        if block:
            return text.replace('</head>', block + '</head>', 1)
    return text
